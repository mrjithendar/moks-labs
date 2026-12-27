# PromQL panel queries from a public Grafana tour, run with promtool unit tests

**8 checks passed** in run 1.

| | |
| --- | --- |
| Article | [A Public Grafana You Can Learn From: Live k3s Dashboards Behind a Cloudflare Check](https://jithendar.com/blog/public-grafana-read-only-dashboards-k3s-cloudflare) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/1bf141b9b287/articles/public-grafana-read-only-dashboards-k3s-cloudflare) |
| Finished | 2026-12-27 06:04:17 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 3.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
promtool, version 3.17.0 (branch: HEAD, revision: 09044a3c117f4690a75518ae0ef591a9c7181939)
ok - CPU used: container!="" and container!="POD" count the 1 busy core once (1 of 4 cores = 0.25)
ok - CPU used without the container filters counts the same CPU more than once (0.75 here, not 0.25)
ok - p95: sum by (le) keeps the bucket boundaries and gives a percentile (460 ms for these buckets)
ok - p95: dropping le from the sum leaves histogram_quantile with nothing (empty result)
ok - Jobs finished: with or vector(0) and no data the panel shows 0
ok - Jobs finished: without or vector(0) and no data the result is empty (No data)
ok - increase() alone loses the first value of a series that appears inside the window (0)
ok - increase() plus min_over_time(...) unless x offset recovers the first value (5)
0 check(s) failed
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
