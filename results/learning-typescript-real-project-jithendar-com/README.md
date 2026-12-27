# TypeScript tutorial: runtime results of the article's JS and TS snippets

**17 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Learning TypeScript Through a Real Project: How I Use It on jithendar.com](https://jithendar.com/blog/learning-typescript-real-project-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/e72813471c62/articles/learning-typescript-real-project-jithendar-com) |
| Finished | 2026-12-27 06:55:21 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 2.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
node v26.15.0
python 3.12.3
node can run .ts by stripping types: True
ok JS readingTime with typo 'wordz' returns 'NaN min read'
ok compiled readingTime({words:1800}) prints '9 min read'
ok tagSlug('Argo CD') is 'argo-cd'
ok tagSlug(42) throws 'TypeError: tag.toLowerCase is not a function' at runtime
ok readingTime(1800) is '9 min read'
ok readingTime(1800, 300) is '6 min read'
ok string '1800' still works at runtime through conversion
ok first console.log prints undefined
ok second throws TypeError: Cannot read properties of undefined (reading 'toUpperCase')
ok readonly does not freeze the object at runtime
ok data.title.toUpperCase() works, data.tilte.toUpperCase() crashes at runtime
ok firstOr gives 3.0 and A; ?. with ?? gives TYPESCRIPT and 'no tags'
ok safeJsonTitle returns Hello / Untitled for bad JSON, null and non-string title
ok lastOr gives 3 and 'none'; formatTags gives 'a, b' and 'a / b'
ok str keeps non-empty strings and maps everything else to null
ok client key regex accepts 8-64 safe characters only
ok canPost true only for open; modeLabel('locked') is Locked
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
