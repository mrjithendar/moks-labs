# Docker image size gate: +15% comparison logic, exit codes and quoted numbers

**24 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Docker Image Size Check in GitHub Actions: A CI Gate That Fails at +15%](https://jithendar.com/blog/docker-image-size-check-github-actions-ci-gate) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/0dfaabfa110b/articles/docker-image-size-check-github-actions-ci-gate) |
| Finished | 2026-12-26 09:33:00 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 3.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
3.12.3
gzip 1.12
compressor: gzip
ok     uncompressed size is taken from docker image inspect .Size
ok     compressed size is the byte count of docker save piped through pigz or gzip
ok     seo-agent limit unpacked is 2,278,774,724 bytes
ok     seo-agent limit compressed is 553,078,685 bytes
ok     baseline unpacked is 1,889.7 MiB
ok     baseline compressed is 458.7 MiB
ok     about 1.98 GB unpacked and about 481 MB compressed
ok     LanceDB growth is +105 MiB, +28.9%
ok     compressed number changed -1.8% across the runner change
ok     unpacked size is about four times the earlier one
ok     unpacked size exactly at 2,278,774,724 passes
ok     unpacked size of 2,278,774,725 against the 1,981,543,239 baseline fails (exit 1)
ok     +14.9% passes
ok     +15.1% fails with exit 1
ok     a smaller image prints a negative change and passes
ok     compressed size alone over the limit fails the gate
ok     uncompressed size alone over the limit fails the gate
ok     baseline of 1 byte prints a huge positive change and exits 1
ok     baseline set to the printed numbers exits 0
ok     null baseline reports sizes and skips the gate
ok     MAX_GROWTH=0.5 lets +28.9% pass
ok     default 0.15 fails +28.9%
ok     table goes to GITHUB_STEP_SUMMARY when set, to stdout otherwise
ok     script does not work under sh/dash (needs Bash)
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
