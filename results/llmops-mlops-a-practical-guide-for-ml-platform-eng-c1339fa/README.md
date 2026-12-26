# LLM service metrics: PromQL queries, scrape job, and fallback counting logic

**15 checks passed** in run 1.

| | |
| --- | --- |
| Article | [LLMOps & MLOps: a practical guide for ML platform engineers](https://jithendar.com/blog/llmops-mlops-a-practical-guide-for-ml-platform-engineers-tq8j) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/7ab6515f3aac/articles/llmops-mlops-a-practical-guide-for-ml-platform-eng-c1339fa) |
| Finished | 2026-12-26 06:50:39 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
promtool, version 3.17.0 (branch: HEAD, revision: 09044a3c117f4690a75518ae0ef591a9c7181939)
yq (https://github.com/mikefarah/yq/) version v4.55.1
ok     fallback ratio query gives rules/(all) = 0.25 for 1 rules vs 3 model reports
ok     model failure ratio query counts error+unusable over all calls per model = 0.2
ok     age query with gauge 0 returns time() itself (600 at eval time 600 s)
ok     age query with a real timestamp (300) returns the seconds since it (300 at 600 s)
ok     guarded age query returns nothing while the gauge is still 0
ok     guarded age query still returns the age once the gauge is above 0
ok     scrape job from the article is a valid Prometheus scrape config
ok     headless Service (clusterIP None) name and port 9464 match the DNS A-record scrape job
ok     on Python >= 3.10 the script's functions are defined without error
ok     all labelled series (ok/error/unusable, model/rules) exist at 0 before any call, gauge is 0
ok     a provider error counts as outcome=error, builds a rules report and does not set the gauge
ok     an unusable answer counts as outcome=unusable (not ok), falls back to rules, gauge stays 0
ok     a usable answer counts as ok, builds a model report and sets the last-success gauge
ok     over 300 random calls: model-call outcomes add up to 300 and reports add up to 300
ok     reports from the model equal ok calls; rules reports equal error + unusable calls

15 checks, 0 NOT OK
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
