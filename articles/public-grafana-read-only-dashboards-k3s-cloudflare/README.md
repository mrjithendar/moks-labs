# PromQL panel queries from a public Grafana tour, run with promtool unit tests

Compares the commands and code of one article with what it says about them:

- The CPU used query, with container!="" and container!="POD", counts each container's CPU once
- Without those container filters the per-pod total series makes the same CPU count twice
- histogram_quantile over sum by (le) of rate() of bucket series returns a percentile
- Without le in the sum, histogram_quantile has nothing to work with and returns nothing
- or vector(0) returns 0 instead of no data when no series exists
- increase() alone loses the first value of a series that first appears inside the window
- Adding min_over_time(...) unless x offset recovers the first value of the new series

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
