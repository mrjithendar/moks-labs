# What four relabeling rules save in Prometheus, and what they break

**Passed** in run 2.

| | |
| --- | --- |
| Article | [How We Implemented Logging, Tracing, and Observability on jithendar.com](https://jithendar.com/blog/logging-tracing-observability-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/e714ed29d070/prometheus-cardinality) |
| Finished | 2026-12-25 17:18:55 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 526.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py recompute out
date: 2026-12-25
system: Ubuntu 24.04.5 LTS, x86_64, 6 CPUs seen
load before the test: 5.36
prometheus: 3.17.0
python: 3.12.3
fleet: 40 made-up proxies with 650 series each, read every 2 s
trials: 3 for each rule, 12 s to settle, then 30 s

Series and cost, the median of the trials
  rule           trials  scraped     kept   active   fewer  memory MB       (range)  CPU %
  none                3    26000    26000    26000    0.0%      131.7   129.8-132.6   15.6
  drop-internal       3    26000    10000    10000   61.5%      116.5   116.4-118.7   14.0
  allowlist           3    26000     5200     5200   80.0%      114.2   113.0-115.2   16.3
  labeldrop           3    26000    26000    24000    7.7%      134.8   133.6-140.5   14.1

What the dashboards ask, answered in how many trials
  rule             requests     errors       mean        p95 cache_hits   cache hits, against the true number
  none                  3/3        3/3        3/3        3/3        3/3   right in 3 of 3
  drop-internal         3/3        3/3        3/3        3/3        3/3   right in 3 of 3
  allowlist             3/3        3/3        3/3        0/3        3/3   right in 3 of 3
  labeldrop             3/3        3/3        3/3        3/3        3/3   right in 0 of 3

Samples Prometheus refused as duplicates
  none           0, 0, 0
  drop-internal  0, 0, 0
  allowlist      0, 0, 0
  labeldrop      0, 0, 0

Raw files (SHA-256)
  trials.csv  01f8d18496d42d5757ed7d0c667736a22850e103118a05b12b628e178ed4d0dc

How many series a rule removes follows from the made-up fleet. It is not a figure for any real system.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
