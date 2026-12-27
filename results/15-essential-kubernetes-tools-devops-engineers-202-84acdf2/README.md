# Kustomize overlay render and PrometheusRule checks from the Kubernetes tools article

**11 checks passed** in run 1.

| | |
| --- | --- |
| Article | [15 Essential Kubernetes Tools for DevOps Engineers in 2026, Part 1: Deployment, GitOps and Operations](https://jithendar.com/blog/15-essential-kubernetes-tools-devops-engineers-2026-part-1) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/e0878a27e00e/articles/15-essential-kubernetes-tools-devops-engineers-202-84acdf2) |
| Finished | 2026-12-27 06:42:20 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 7.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Client Version: v1.37.2
Kustomize Version: v5.8.1
promtool, version 3.17.0 (branch: HEAD, revision: 09044a3c117f4690a75518ae0ef591a9c7181939)
ok    kubectl kustomize overlays/production succeeds
ok    overlay renders 3 replicas
ok    overlay renders image tag 1.5.0
ok    overlay renders namespace shop
ok    overlay renders LOG_LEVEL=warn
ok    patch adds requests cpu 250m / memory 256Mi and limit 512Mi
ok    generator appends a content hash to the ConfigMap name and the Deployment reference is rewritten
ok    base label app.kubernetes.io/part-of: shop is applied
ok    PrometheusRule groups pass promtool check rules (3 rules)
ok    ShopWebHighErrorRatio is not firing at 5m (pending) and fires at 20m with 10% 5xx
ok    the kubernetes-pods scrape job is a valid Prometheus config
all passed
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
