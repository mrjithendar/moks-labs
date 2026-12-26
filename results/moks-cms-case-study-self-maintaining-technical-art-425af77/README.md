# Verification outcomes list and evidence-expiry rule from the case study

**12 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Case Study: Technical Articles That Check and Repair Themselves](https://jithendar.com/blog/moks-cms-case-study-self-maintaining-technical-articles) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/c9ff2632f3d6/articles/moks-cms-case-study-self-maintaining-technical-art-425af77) |
| Finished | 2026-12-26 06:27:16 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
v26.15.0
3.12.3
ok the outcomes list holds exactly seven fixed outcomes
ok the outcomes are the seven named in the article
ok a passed outcome with no verification date becomes evidence_expired
ok a passed outcome older than 30 days becomes evidence_expired
ok a recent passed outcome stays passed
ok a passed outcome with an unreadable date becomes evidence_expired
ok skipped, unsupported and unavailable are never turned into a pass
ok a failed outcome stays failed
ok the article lists eight maintenance statuses
ok PR #595 was deployed (01:40) after it was merged (01:29)
ok PR #602 was deployed (02:24) after it was merged (01:45)
ok PR #613 was deployed (02:57) after it was merged (02:49)
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
