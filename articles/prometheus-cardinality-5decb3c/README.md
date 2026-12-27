# Prometheus cardinality script output, rule files and PromQL checks with promtool

Compares the commands and code of one article with what it says about them:

- cardinality.py prints the series count and memory estimate for the test shop with 10,000 users and 3 pods (300000 series, 879 MiB)
- cardinality.py ranks user_id, route, code and build with the series left without each (30, 60000, 150000, 300000) and the stated labeldrop verdicts
- cardinality.py marks build as safe to drop and user_id as wrong to drop on a small page
- cardinality.py exits with an error when there are no metrics on standard input
- promtool accepts the three alert rules from the article
- promtool accepts the scrape config with labeldrop and sample_limit
- max(count without (user_id) (http_requests_total)) gives the number of merged series (3 for 3 users), and the build label gives 1
- The recording rule sums away user_id, instance and build and gives the true total rate

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
