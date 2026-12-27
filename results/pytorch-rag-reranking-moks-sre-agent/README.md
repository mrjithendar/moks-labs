# MOKS reranker snippets: ordering rules, response validation, breaker and capacity gate

**27 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How I Added a PyTorch Cross-Encoder Reranker to MOKS, My AI SRE Agent](https://jithendar.com/blog/pytorch-rag-reranking-moks-sre-agent) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/d9740039e254/articles/pytorch-rag-reranking-moks-sre-agent) |
| Finished | 2026-12-27 07:02:15 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 0.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok limit: unset keeps the ceiling
ok limit: a setting below the ceiling lowers it
ok limit: a setting above the ceiling cannot raise it
ok identifiers: S3 is too short, nothing protected
ok identifiers: long ones kept, duplicates removed, order kept
ok _prepare: at most 4 chunks per document
ok _prepare: identical text is not sent twice
ok _prepare: window of 30, remaining rows keep their order
ok ordering: pinned first in original order, then current by score, then superseded/deprecated, then the rest
ok ordering: ties fall back to the previous order
ok _parse: a complete answer is accepted
ok _parse: refuses the whole answer on a missing id
ok _parse: refuses the whole answer on an extra id
ok _parse: refuses the whole answer on a duplicate id
ok _parse: refuses the whole answer on a NaN score
ok _parse: refuses the whole answer on an infinite score
ok _parse: refuses the whole answer on a boolean score
ok _parse: refuses the whole answer on an extra key in a row
ok _parse: refuses the whole answer on a non-dict body
ok _parse: a different model revision is model_mismatch
ok breaker: four failures do not open the circuit
ok breaker: the fifth failure opens it for 30 seconds
ok breaker: one more failure after the window reopens it straight away
ok gate: 12 simultaneous requests with 1 worker and 4 queue places give 5 accepted and 7 refused
ok gate: work is told how long it waited (non-negative numbers)
ok gate: slots are free again once the computation has finished
ok gate: a new request is accepted after the slots are freed
failed: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
