# MOKS reranker snippets: ordering rules, response validation, breaker and capacity gate

Compares the commands and code of one article with what it says about them:

- Deployment limits can lower but never raise the hard ceilings in schemas.limit
- identifiers() drops matches shorter than four characters (such as S3) and removes duplicates
- _prepare builds a window of at most 30 rows, at most 4 per document, with no identical text twice, and the rest keep their order
- Exact-identifier passages stay pinned first in their original order, superseded and deprecated ones go last, and ties keep the previous order
- _parse refuses a whole answer for a missing, extra or duplicate id, a NaN or boolean score, extra keys, or a different model revision
- The circuit breaker opens only at the fifth consecutive failure, for 30 seconds, and one more failure reopens it straight away
- With 1 worker and 4 queue places, 12 simultaneous requests give 5 accepted and 7 refused, and the slot is freed only when the work ends

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
