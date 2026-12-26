# Number grounding: whole-token matching and critical-number extraction from the article's code

**17 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Fact-check LLM output against sources in code: number grounding, 8-gram overlap and quote checks](https://jithendar.com/blog/fact-check-llm-output-against-sources-quality-gates) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/c7b04ba774c7/articles/fact-check-llm-output-against-sources-quality-gate-925408a) |
| Finished | 2026-12-26 06:14:28 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 0.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok '80%' yields the token 80
ok '80 ms' and '80 %' both reduce to 80
ok numbers 0 to 3 are skipped as trivial
ok 17 is kept while 2 is skipped
ok '10 maintainers' yields token 10
ok '1,200 users' yields token 1,200
ok 10 is not supported by 'Released in 2010 with 4 maintainers.'
ok 10 is supported by 'It has 10 maintainers.'
ok 1.3 is not supported by 'Version 1.35 is out.'
ok 1.2 is not supported by 1.2.3
ok 1.2 is not supported by v11.2
ok 1.3 is supported by a standalone 1.3
ok '1,200' in the draft is supported by '1200' in the source
ok '1.5' is not supported by '1,500,000'
ok '50' is not supported by 'half'
ok 'Since 2019' fails when no source says 2019
ok 'Since 2019' passes when a source says 2019
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
