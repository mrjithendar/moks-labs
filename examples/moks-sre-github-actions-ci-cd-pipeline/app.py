"""The smallest service that the pipeline can release: it answers a health check and says which commit it was built from."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COMMIT = os.environ.get("GIT_COMMIT", "dev")


def answer(path: str) -> tuple[int, dict]:
    if path == "/healthz":
        return 200, {"status": "ok"}
    if path == "/api/health":
        return 200, {"status": "ok", "commit": COMMIT}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = answer(self.path)
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
