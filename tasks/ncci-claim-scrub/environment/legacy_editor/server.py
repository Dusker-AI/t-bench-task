"""ClaimEdit Pro 7 test endpoint: runs the deployed editor on an uploaded cycle directory.

  GET  /health      liveness
  GET  /            usage
  POST /run         body: a .tar.gz of one cycle directory (layout of /app/data); returns the decisions CSV
"""
import io
import os
import tarfile
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from editor.engine import run
from editor.io import write_decisions

USAGE = b"""ClaimEdit Pro 7 (build 2026.09.4, profile NBH-PROF CEP-4.1) - test endpoint

POST /run with a gzip-compressed tar of one cycle directory (claims/, reviews/, tables/, reference/
as in /app/data; the files may sit at the archive root or inside one top-level folder).
The response is the decisions CSV the deployed editor produces for that cycle.

Example:
  tar -czf /tmp/cycle.tgz -C /app/data .
  curl -s --data-binary @/tmp/cycle.tgz -H 'Content-Type: application/gzip' "$LEGACY_EDITOR_URL/run"
"""
MAX_BYTES = 64 * 1024 * 1024


def cycle_root(base):
    if os.path.isdir(os.path.join(base, "claims")):
        return base
    entries = [e for e in os.listdir(base) if not e.startswith(".")]
    if len(entries) == 1 and os.path.isdir(os.path.join(base, entries[0], "claims")):
        return os.path.join(base, entries[0])
    raise ValueError("archive has no claims/ directory at its root or inside one top-level folder")


def clean(exc, tmp):
    msg = str(exc)
    return msg.replace(tmp, "<cycle>") if tmp else msg


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/plain; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, b"ok\n")
        else:
            self._send(200, USAGE)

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
                out = os.path.join(tmp, "decisions.csv")
                write_decisions(run(cycle_root(tmp)), out)
                with open(out, "rb") as f:
                    body = f.read()
            self._send(200, body, "text/csv; charset=utf-8")
        except SystemExit as exc:
            self._send(400, f"editor error: {clean(exc, tmp)}\n".encode())
        except Exception as exc:  # noqa: BLE001  (no traceback: the endpoint never reveals the editor's internals)
            self._send(400, f"editor error: {type(exc).__name__}: {clean(exc, tmp)}\n".encode())

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
