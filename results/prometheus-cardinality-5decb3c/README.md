# Prometheus cardinality script output, rule files and PromQL checks with promtool

**18 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Prometheus cardinality: what one label costs, and how to remove it without wrong numbers](https://jithendar.com/blog/prometheus-cardinality) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/501e8fb52e93/articles/prometheus-cardinality-5decb3c) |
| Finished | 2026-12-27 01:36:26 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 4.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
promtool, version 3.17.0 (branch: HEAD, revision: 09044a3c117f4690a75518ae0ef591a9c7181939)
ok cardinality.py runs on a 100,000 series page
ok script prints: 300000 series from 3 target(s), roughly 879 MiB at 3 KiB each
ok script prints: http_requests_total: 300000 series
ok script prints: LABEL VALUES SERIES WITHOUT IT LABELDROP
ok script prints: user_id 10000 30 wrong: merges up to 10000 series into one
ok script prints: route 5 60000 wrong: merges up to 5 series into one
ok script prints: code 2 150000 wrong: merges up to 2 series into one
ok script prints: build 1 300000 safe on this page
ok script output has exactly these lines in this order
ok small page: user_id leaves 10 series and labeldrop is wrong
ok small page: build is safe to drop
ok empty input stops with a message
ok promtool accepts all three alert rules
ok promtool accepts the labeldrop scrape config with sample_limit
ok max(count without (user_id) ...) is 3 when 3 users would merge
ok max(count without (build) ...) is 1, so dropping build is safe
ok recording rule sums the 3 users into the right total of 3 requests a second
ok control: the unit test fails when the wrong number (1) is expected
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
