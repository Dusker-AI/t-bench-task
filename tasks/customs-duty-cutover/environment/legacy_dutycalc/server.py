"""DutyCalc 5 test endpoint: runs the deployed duty engine on an uploaded broker export.

  GET  /health      liveness
  GET  /            usage
  POST /run         body: a .tar.gz of one batch directory (layout of /app/data); returns duties.csv
"""
import io
import os
import tarfile
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dutycalc5 import model

DEPLOYED = list(model.LEGACY)   # the KESTREL-HG profile DutyCalc 5 still runs (HTS Rev. 12, FY2025 fees, entry-date FX)
USAGE = b"""DutyCalc 5 (build 5.8.2, profile KESTREL-HG) - test endpoint

POST /run with a gzip-compressed tar of one batch directory (entries.csv and lines.csv, as in /app/data; batch.json
and README.md are optional; the files may sit at the archive root or inside one top-level folder). The response is
the duties.csv DutyCalc 5 produces for that batch.

Example:
  tar -czf /tmp/batch.tgz -C /app/data .
  curl -s --data-binary @/tmp/batch.tgz -H 'Content-Type: application/gzip' "$DUTYCALC_URL/run"
"""
MAX_BYTES = 64 * 1024 * 1024


def root_of(base):
    if os.path.isfile(os.path.join(base, "entries.csv")):
        return base
    entries = [e for e in os.listdir(base) if not e.startswith(".")]
    if len(entries) == 1 and os.path.isfile(os.path.join(base, entries[0], "entries.csv")):
        return os.path.join(base, entries[0])
    raise ValueError("archive has no entries.csv at its root or inside one top-level folder")


def clean(exc, tmp):
    msg = str(exc)
    return msg.replace(tmp, "<batch>") if tmp else msg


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
                out = os.path.join(tmp, "duties.csv")
                model.write(model.compute(model.load(root_of(tmp)), DEPLOYED), out)
                with open(out, "rb") as f:
                    body = f.read()
            self._send(200, body, "text/csv; charset=utf-8")
        except Exception as exc:  # noqa: BLE001  (no traceback: the endpoint never reveals the engine's internals)
            self._send(400, f"dutycalc error: {type(exc).__name__}: {clean(exc, tmp)}\n".encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
