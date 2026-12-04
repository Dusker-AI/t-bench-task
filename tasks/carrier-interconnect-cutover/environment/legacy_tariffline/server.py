"""TariffLine 6 test endpoint: runs the deployed rating engine on an uploaded billing period directory.

  GET  /health      liveness
  GET  /            usage
  POST /run         body: a .tar.gz of one billing period directory (layout of /app/data); returns the invoice JSON
"""
import io
import json
import os
import tarfile
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tariffline import model

DEPLOYED = list(model.LEGACY)   # the NORTHGATE-2026 profile TariffLine 6 still runs (last updated in March 2026)
USAGE = b"""TariffLine 6 (release 6.4.2, profile NORTHGATE-2026) - rating test endpoint

POST /run with a gzip-compressed tar of one billing period directory (period.json, customer.json, deck.csv,
notifications.csv and the CDR files that period.json lists, as in /app/data; the files may sit at the archive root or
inside one top-level folder). The response is the invoice JSON TariffLine 6 produces for that period: every call
rated, the invoice lines, the surcharge lines and the total.

Example:
  tar -czf /tmp/period.tgz -C /app/data .
  curl -s --data-binary @/tmp/period.tgz -H 'Content-Type: application/gzip' "$TARIFFLINE_URL/run"
"""
MAX_BYTES = 64 * 1024 * 1024


def root_of(base):
    if os.path.isfile(os.path.join(base, "period.json")):
        return base
    entries = [e for e in os.listdir(base) if not e.startswith(".")]
    if len(entries) == 1 and os.path.isfile(os.path.join(base, entries[0], "period.json")):
        return os.path.join(base, entries[0])
    raise ValueError("archive has no period.json at its root or inside one top-level folder")


def clean(exc, tmp):
    msg = str(exc)
    return msg.replace(tmp, "<period>") if tmp else msg


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/plain; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(200, b"ok\n" if self.path == "/health" else USAGE)

    def do_POST(self):
        if self.path.rstrip("/") != "/run":
            self._send(404, b"unknown endpoint; POST /run\n")
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BYTES:
            self._send(400, b"send a .tar.gz body of at most 64 MB\n")
            return
        data = self.rfile.read(length)
        tmp = ""
        try:
            with tempfile.TemporaryDirectory() as tmp:
                with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tar:
                    tar.extractall(tmp, filter="data")
                result = model.compute(model.load(root_of(tmp)), DEPLOYED)
            self._send(200, json.dumps(result, indent=1).encode(), "application/json")
        except Exception as exc:  # noqa: BLE001  (no traceback: the endpoint never reveals the engine's internals)
            self._send(400, f"tariffline error: {type(exc).__name__}: {clean(exc, tmp)}\n".encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
