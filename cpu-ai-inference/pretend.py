"""A pretend Ollama for `test.py selftest`: the same addresses and fields, invented answers, no model."""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Pretend(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def answer(self, *lines):
        self.send_response(200)
        self.end_headers()
        for line in lines:
            self.wfile.write(json.dumps(line).encode() + b"\n")
            self.wfile.flush()
            time.sleep(0.002)

    def do_GET(self):
        self.answer({"version": "0.0.0"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(0.01)
        if self.path == "/api/embed":
            return self.answer({"embeddings": [[0.0, 1.0]] * len(body["input"]), "load_duration": 10**7, "prompt_eval_count": 20 * len(body["input"])})
        n = body["options"]["num_predict"]
        # The first line is empty, as a thinking model's can be, and must not count as the first word.
        self.answer({"response": ""}, *({"response": "word "} for _ in range(n)),
                    {"response": "", "done": True, "load_duration": 10**7, "prompt_eval_count": 40, "eval_count": n, "eval_duration": n * 10**6})


if __name__ == "__main__":
    if sys.argv[1:] != ["serve"]:
        sys.exit(__doc__)
    host, port = os.environ["OLLAMA_HOST"].rsplit(":", 1)
    ThreadingHTTPServer((host, int(port)), Pretend).serve_forever()
