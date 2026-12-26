# Trivy vs Grype article: compare.py counts, version normalising and output format

**Passed** in run 2.

| | |
| --- | --- |
| Article | [Trivy vs Grype: a container scanner comparison you can repeat](https://jithendar.com/blog/trivy-vs-grype) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/bdd02b0015a8/articles/trivy-vs-grype) |
| Finished | 2026-12-26 14:36:46 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok: prefixes go, v and 0: are removed so the same finding matches (both: 3, no differences)
ok: the same finding in many rows is counted once
ok: a vendor advisory with several CVEs is not split: its CVEs and the advisory ID show as differences; lines are tab separated, tool first, sorted, Trivy before Grype
ok: a result without Vulnerabilities is skipped without error
ok: a Trivy report with no Results gives zero counts
ok: same CVE under a different package name is a difference (key includes package name)
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
