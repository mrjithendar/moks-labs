# What relabeling saves in Prometheus, and what it breaks

**Status:** not run yet. The files in `made-up/` are invented and only check the report program.

**Question:** how much memory and CPU does Prometheus save when a scrape rule drops series, and can it still answer what
the dashboards and alerts ask?

**What would count against dropping series:** the same memory with fewer series, or a question that is no longer
answered, or answered wrongly.

## Method

`exporter.py` stands in for 40 proxies with 650 series each. Prometheus reads them every 2 seconds, on 127.0.0.1 only.

| Rule | What it does |
| --- | --- |
| `none` | keeps everything |
| `drop-internal` | drops the proxies' internal statistics by name |
| `allowlist` | keeps only named metrics, and forgets the histogram buckets |
| `labeldrop` | removes one label, so that several series get the same name |

Each rule runs three times, with a new Prometheus and an empty database. It settles for 12 seconds and is measured for
30. Another rule goes first in each trial. Then five questions go to Prometheus: request rate, error rate, mean and p95
duration, and a sum whose true value is known.

## Raw files

`trials.csv` has one row per trial: series offered, scraped, kept and active, memory, CPU seconds, the five answers, the
true sum and the samples refused as duplicates. An empty answer means that Prometheus had none.

## Not tested

A real cluster, Istio or Traefik, long retention, compaction, queries under load, remote write. **How many series a rule
removes follows from the made-up fleet**, so the percentage is no finding. The figure of about 46,000 to 11,000 series in
[k8s-deployments](https://github.com/mrjithendar/k8s-deployments/blob/master/deploy/minikube/istio/README.md) is a note
from 19 November 2026 about a real cluster. This test doesn't repeat it.

## Repeat it

It needs Python 3.10 or newer and `prometheus`.

```bash
python3 test.py run out         # an estimated 12 minutes
python3 test.py recompute out   # the report, from the raw files
```

## Changes

- 2026-12-22: first version, before any run.
