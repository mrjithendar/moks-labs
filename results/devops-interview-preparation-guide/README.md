# Interview guide Python problems: log parser, retry backoff and health check behave as described

**19 checks passed** in run 2.

| | |
| --- | --- |
| Article | [The Complete Interview Prep Guide: Linux, Kubernetes, AWS, Python, MCP and AI System Design](https://jithendar.com/blog/devops-interview-preparation-guide) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/b646e9044623/articles/devops-interview-preparation-guide) |
| Finished | 2026-12-29 03:09:58 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 4.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok status mix counts every valid line and skips malformed ones
ok top 5xx paths are ranked by count
ok query strings are stripped so paths group together
ok nearest-rank p95 of ten values 0.1..1.0 is 1.0
ok nearest-rank p95 of a single value is that value
ok p95 helper on 1..20 style list returns an element of the list
ok script does not crash on invalid bytes in the log
ok script prints status codes, top 5xx paths and p95 lines
ok the line with invalid bytes was still counted
ok succeeds after transient failures in three calls
ok gives up and re-raises the real TimeoutError
ok does not retry bugs (ValueError raised after one call)
ok functools.wraps keeps the wrapped function name
ok full jitter: waits drawn from [0, min(cap, base*2^n)] with one sleep fewer than attempts
ok an HTTP 503 answer is reported as a status, not as an exception
ok a timeout gives status None and the error name in the detail
ok check_all yields one result per URL
ok an unreachable URL prints FAIL --- and the script exits 1
ok with no failures the exit code is 0
ALL OK
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
