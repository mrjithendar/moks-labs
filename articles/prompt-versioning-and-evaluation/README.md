# Prompt comparison harness: regression gate output and exit codes

Compares the commands and code of one article with what it says about them:

- With the made-up v1/v2 results, compare.py prints 'v1: 5/6 v2: 4/6' and 'BLOCK: regressions on q4, q5' and exits with status 1
- v2 fixes q6 but breaks q4 and q5, which v1 passed
- A candidate with no regressions prints ALLOW and exits 0
- A candidate that gains one question and loses one has the same total but is still blocked
- The substring check accepts 'kubectl get pods -n demo' for 'kubectl get pods' and ignores case
- The unmodified call_model raises NotImplementedError
- The question set has six questions and the artifact files parse as JSON

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
