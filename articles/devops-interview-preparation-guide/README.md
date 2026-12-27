# Interview guide Python problems: log parser, retry backoff and health check behave as described

Compares the commands and code of one article with what it says about them:

- The access-log script gives the status mix, the top 5xx paths and a nearest-rank p95 per path, and groups paths with their query strings stripped
- Malformed lines are skipped and invalid bytes in the log file do not crash the run
- The retry decorator succeeds after transient failures, and gives up and re-raises the real error when attempts run out
- The retry decorator does not retry other errors such as ValueError, and keeps the wrapped function's name via functools.wraps
- The retry sleeps use full jitter in [0, min(cap, base*2^n)] and the injectable sleep makes the tests instant
- The health check counts 4xx/5xx answers as a status, treats 200 to 399 as healthy, and exits non-zero when a URL fails

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
