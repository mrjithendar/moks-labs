# LLM cost and latency Prometheus alert rules and PromQL checked with promtool, plus the instrumentation sketch

Compares the commands and code of one article with what it says about them:

- The alert rules from the article pass promtool check rules, including the multiwindow form
- The admin burn-rate alert fires above 2x the even monthly rate and stays quiet below it
- The Ask the Blog daily-cap alert fires above $0.80 per rolling day and stays quiet below it
- The p95 latency alert fires when the slow tail is above 20 seconds and stays quiet for fast calls
- histogram_quantile returns the last finite bucket bound (60) when observations fall in +Inf
- The p50 and time-to-first-token queries return the expected interpolated values
- The output tokens per second query returns the right rate per model
- increase() copes with a counter reset
- The multiwindow expression stops alerting after the burn has stopped while the single-window rule keeps firing
- The Python sketch creates its series up front, records no time to first token when None, prices tokens from per-million rates, and raises KeyError for an unpriced model

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 3 minutes.
