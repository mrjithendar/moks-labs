import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
print("python", sys.version.split()[0])
# Note: pytest is not available here, so the article's pytest tests are re-written as plain checks.

failed = 0


def check(desc, cond, detail=""):
    global failed
    if cond:
        print("ok", desc)
    else:
        failed += 1
        print("NOT OK", desc, detail)


# ---------- Problem 1: access log ----------
import access_log


def mk(path, status, rt, q="", ua="curl/8.0"):
    return f'10.0.0.1 - - [10/Oct/2026:13:55:36 +0000] "GET {path}{q} HTTP/1.1" {status} 512 "-" "{ua}" {rt}\n'


lines = []
for i in range(1, 11):
    lines.append(mk("/api/orders", 500 if i <= 3 else 200, i / 10, "?id=%d" % i))
lines.append(mk("/api/pay", 502, "0.5"))
lines.append(mk("/missing", 404, "0.01"))
lines.append("garbage line\n")
lines.append('10.0.0.1 - - [10/Oct/2026:13:55:36 +0000] "GET /x HTTP/1.1" 200 5 "-" "curl"\n')  # no request time
rep = access_log.summarise(lines)
check("status mix counts every valid line and skips malformed ones",
      rep["statuses"] == {"500": 3, "200": 7, "502": 1, "404": 1}, rep["statuses"])
check("top 5xx paths are ranked by count",
      rep["top_5xx"] == [("/api/orders", 3), ("/api/pay", 1)], rep["top_5xx"])
check("query strings are stripped so paths group together",
      set(rep["p95"]) == {"/api/orders", "/api/pay", "/missing"}, set(rep["p95"]))
check("nearest-rank p95 of ten values 0.1..1.0 is 1.0",
      rep["p95"].get("/api/orders") == 1.0, rep["p95"].get("/api/orders"))
check("nearest-rank p95 of a single value is that value", rep["p95"].get("/api/pay") == 0.5)
check("p95 helper on 1..20 style list returns an element of the list", access_log.p95([3.0, 1.0, 2.0]) == 3.0)

tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
logp = os.path.join(tmp, "access.log")
with open(logp, "wb") as fh:
    fh.write("".join(lines).encode())
    fh.write(mk("/bytes", 200, "0.2").replace("curl/8.0", "bad\x00").encode().replace(b"bad\x00", b"bad\xff\xfe"))
r = subprocess.run([sys.executable, os.path.join(HERE, "access_log.py"), logp],
                   capture_output=True, text=True, timeout=30)
check("script does not crash on invalid bytes in the log", r.returncode == 0, r.stderr[-300:])
check("script prints status codes, top 5xx paths and p95 lines",
      "status codes:" in r.stdout and "top 5xx paths:" in r.stdout and "p95 1.000s  /api/orders" in r.stdout,
      r.stdout)
check("the line with invalid bytes was still counted", "/bytes" in r.stdout, r.stdout)

# ---------- Problem 2: retry ----------
import retry as retry_mod
from retry import retry

calls = []


@retry(attempts=3, sleep=lambda _: None)
def flaky():
    calls.append(1)
    if len(calls) < 3:
        raise ConnectionError("reset by peer")
    return "ok"


check("succeeds after transient failures in three calls", flaky() == "ok" and len(calls) == 3, len(calls))


@retry(attempts=2, sleep=lambda _: None)
def always_down():
    raise TimeoutError("upstream timeout")


try:
    always_down()
    got = None
except TimeoutError as e:
    got = e
check("gives up and re-raises the real TimeoutError", isinstance(got, TimeoutError))

bug_calls = []


@retry(attempts=5, sleep=lambda _: None)
def buggy():
    bug_calls.append(1)
    raise ValueError("bad input")


try:
    buggy()
    got = None
except ValueError as e:
    got = e
check("does not retry bugs (ValueError raised after one call)",
      isinstance(got, ValueError) and len(bug_calls) == 1, len(bug_calls))
check("functools.wraps keeps the wrapped function name", flaky.__name__ == "flaky", flaky.__name__)

sleeps, bounds = [], []


def fake_uniform(a, b):
    bounds.append((a, b))
    return b


with mock.patch.object(retry_mod.random, "uniform", fake_uniform):
    @retry(attempts=4, base=0.2, cap=0.5, sleep=sleeps.append)
    def down():
        raise ConnectionError("x")

    try:
        down()
    except ConnectionError:
        pass
exp = [(0, 0.2), (0, 0.4), (0, 0.5)]
check("full jitter: waits drawn from [0, min(cap, base*2^n)] with one sleep fewer than attempts",
      len(bounds) == 3 and all(abs(b[1] - e[1]) < 1e-9 and b[0] == 0 for b, e in zip(bounds, exp)), bounds)

# ---------- Problem 3: health check ----------
import health_check


def raise_503(url, timeout=None):
    raise urllib.error.HTTPError(url, 503, "unavailable", {}, None)


with mock.patch.object(urllib.request, "urlopen", raise_503):
    res = health_check.check("http://example.com/h")
check("an HTTP 503 answer is reported as a status, not as an exception", res[1] == 503, res)

with mock.patch.object(urllib.request, "urlopen", side_effect=TimeoutError("slow")):
    res = health_check.check("http://example.com/h")
check("a timeout gives status None and the error name in the detail",
      res[1] is None and res[2].startswith("TimeoutError"), res)

results = list(health_check.check_all(["http://127.0.0.1:9/a", "http://127.0.0.1:9/b"]))
check("check_all yields one result per URL", len(results) == 2, results)

r = subprocess.run([sys.executable, os.path.join(HERE, "health_check.py"), "http://127.0.0.1:9/healthz"],
                   capture_output=True, text=True, timeout=60)
check("an unreachable URL prints FAIL --- and the script exits 1",
      r.returncode == 1 and r.stdout.startswith("FAIL --- http://127.0.0.1:9/healthz"), (r.returncode, r.stdout))
r = subprocess.run([sys.executable, os.path.join(HERE, "health_check.py")], capture_output=True, text=True, timeout=30)
check("with no failures the exit code is 0", r.returncode == 0, r.returncode)

print("FAILED" if failed else "ALL OK")
sys.exit(1 if failed else 0)
