# Multi-arch publish check: jq platform filter and imagetools join commands

**6 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Rebuilding My Container Images for arm64 and amd64 in GitHub Actions](https://jithendar.com/blog/multi-arch-docker-images-github-actions-native-runners) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/f1fb4c2f4367/articles/multi-arch-docker-images-github-actions-native-run-70e77e8) |
| Finished | 2026-12-26 06:54:38 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
jq-1.7
ok     index with arm64 and amd64 prints "linux/amd64 linux/arm64" and does not fail
ok     unknown/unknown attestation entries and entries without platform are not counted
ok     arm64-only index (plus attestation) fails the check with the error message
ok     plain image manifest (no platform list) prints none and fails with "no platform list"
ok     an index with a third platform also fails: platforms must be exactly the two
ok     publish joins pr-N-arm64 and pr-N-amd64 under pr-N, then points latest at pr-N
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
