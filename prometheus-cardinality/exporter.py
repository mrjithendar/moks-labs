"""Made-up metrics of a fleet of proxies, on 127.0.0.1 only. test.py starts it: python3 exporter.py PORT PROXIES

Each proxy serves /metrics/N with the same series, 650 of them:
  400  proxy_internal_*               statistics that no dashboard asks for
   50  app_requests_total             10 routes, 5 status codes
  140  app_request_duration_seconds   10 routes: 12 buckets, a sum and a count each
   60  app_cache_hits_total           10 routes, 6 sessions; the values never change, so their sum is known
"""
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROUTES, CODES, SESSIONS = range(10), (200, 201, 404, 429, 500), range(6)
BUCKETS = ("0.005", "0.01", "0.025", "0.05", "0.1", "0.25", "0.5", "1", "2.5", "5", "10", "+Inf")
PER_PROXY = 400 + 50 + 140 + 60
CACHE_HITS_PER_PROXY = sum(1 + route + 10 * session for route in ROUTES for session in SESSIONS)
STARTED = time.monotonic()

FIXED = "\n".join(
    [line for n in range(40) for line in (f"# TYPE proxy_internal_{n:02d} gauge", *(f'proxy_internal_{n:02d}{{cluster="c{c}"}} {n + c}' for c in range(10)))]
    + ["# TYPE app_cache_hits_total counter"]
    + [f'app_cache_hits_total{{route="/r{route}",session="s{session}"}} {1 + route + 10 * session}' for route in ROUTES for session in SESSIONS])


def page():
    """The fixed series, and request counters that grow with time."""
    seconds = time.monotonic() - STARTED
    out = [FIXED, "# TYPE app_requests_total counter"]
    out += [f'app_requests_total{{route="/r{route}",code="{code}"}} {int(seconds * (20 if code == 200 else 1))}' for route in ROUTES for code in CODES]
    out.append("# TYPE app_request_duration_seconds histogram")
    for route in ROUTES:
        total = int(seconds * 24)
        out += [f'app_request_duration_seconds_bucket{{route="/r{route}",le="{le}"}} {total * (n + 1) // len(BUCKETS)}' for n, le in enumerate(BUCKETS)]
        out += [f'app_request_duration_seconds_sum{{route="/r{route}"}} {total * 0.2:.1f}', f'app_request_duration_seconds_count{{route="/r{route}"}} {total}']
    return "\n".join(out) + "\n"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        body = page().encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
