# RRF scores, grant-based access check, skill scoring and gate helper from an SRE RAG article

**22 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How MOKS works: RAG and SKILL.md playbooks in an AI SRE investigation portal](https://jithendar.com/blog/moks-rag-and-skills-design) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/b646e9044623/articles/moks-rag-and-skills-design) |
| Finished | 2026-12-28 05:59:18 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok first by keyword and third by vector scores 0.0323
ok first in only one list scores 0.0164
ok agreement between rankers beats a single first place
ok identifier ranking passed twice gives top chunk 2/61 = 0.0328
ok doubled identifier top chunk beats the agreement chunk
ok without doubling, the identifier chunk would lose to agreement
ok prod/team-a + dev/team-b may not read prod/team-b
ok may read prod/team-a
ok may read dev/team-b
ok may not read dev/team-a
ok document with wildcard environment is readable by a matching namespace grant
ok fnmatch pattern grants cover matching values
ok one finding match scores 3
ok one keyword match scores 1
ok evidence outranks wording
ok a requested skill gets +100
ok gate with no failures passes
ok gate with failures fails and lists at most 20
ok Secret manifest with data is excluded with its reason
ok Secret manifest without data returns nothing
ok ordinary file returns nothing
ok secret path returns its reason
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
