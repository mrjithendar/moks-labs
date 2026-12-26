# Helm resourceGroup guard rejects typos and lets valid groups render

**Passed** in run 1.

| | |
| --- | --- |
| Article | [Golden Paths Platform Engineering Guide for New Services](https://jithendar.com/blog/golden-paths-platform-engineering) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/833a1f544bf7/articles/golden-paths-platform-engineering) |
| Finished | 2026-12-26 06:37:40 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 4.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
v4.3.2+g8346aaa
ok: every listed group name (and all) is accepted by the helper
ok: a valid group (api) renders its object
ok: a typo in resourceGroup makes the render fail
ok: the error message names the typo and points at docs/ARGOCD_APP_SPLIT.md
ok: a wrong-case name (API) is also refused
ok: without the fail, a typo renders zero objects and no error
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
