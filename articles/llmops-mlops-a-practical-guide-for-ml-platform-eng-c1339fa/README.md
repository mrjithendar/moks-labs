# LLM service metrics: PromQL queries, scrape job, and fallback counting logic

Compares the commands and code of one article with what it says about them:

- The fallback ratio query returns rules reports divided by all reports
- The model failure ratio query divides non-ok model calls by all calls, per model
- time() minus a gauge that is still 0 returns the current Unix time, so an age alert fires right after a restart
- Adding 'and gauge > 0' removes that result before the first usable answer
- The scrape job from the article is accepted by promtool check config
- The headless Service and the DNS scrape job agree on name and port 9464
- The labelled counter series exist at 0 before any call
- Each call is counted once as ok, error or unusable, and each report once as model or rules
- Only a usable model answer sets the last-success gauge

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
