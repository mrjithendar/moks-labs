# RRF scores, grant-based access check, skill scoring and gate helper from an SRE RAG article

Compares the commands and code of one article with what it says about them:

- With RRF_K = 60, a chunk ranked first by keyword and third by vector scores 1/61 + 1/63 = 0.0323
- A chunk first in only one list scores 0.0164
- Passing the identifier ranking twice gives its top chunk 2/61 = 0.0328, which beats the agreement score
- A person with prod/team-a and dev/team-b grants cannot read prod/team-b, but can read each granted pair
- A wildcard environment or namespace on the document side is readable by any matching grant
- A matching finding (3) outscores one keyword match (1), and a requested skill gets +100
- A gate passes only when it has no failures and lists at most 20 failures
- exclusion_reason returns a reason for a Secret manifest with data and nothing for one without

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
