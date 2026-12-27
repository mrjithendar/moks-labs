# Kustomize overlay render and PrometheusRule checks from the Kubernetes tools article

Compares the commands and code of one article with what it says about them:

- The Kustomize overlay renders 3 replicas, image tag 1.5.0, namespace shop and LOG_LEVEL=warn
- The overlay's merged config keeps the base resource requests and limits from the patch
- The ConfigMap generator appends a content hash to the name and rewrites the Deployment reference
- The base label app.kubernetes.io/part-of: shop is applied
- The article's PrometheusRule rules pass promtool check
- The ShopWebHighErrorRatio alert is pending first and fires after its 10m for-period when more than 5% of requests are 5xx
- The plain kubernetes-pods scrape job is a valid Prometheus config

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
