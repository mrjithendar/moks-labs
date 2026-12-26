# Multi-arch publish check: jq platform filter and imagetools join commands

Compares the commands and code of one article with what it says about them:

- The check prints 'linux/amd64 linux/arm64' for an index holding both CPUs
- unknown/unknown attestation entries and entries without a platform are not counted
- An arm64-only index (with an attestation entry) fails the check with the error message
- A plain image manifest with no platform list prints 'none' and fails with 'no platform list'
- An index with an extra platform also fails because the platforms must be exactly two
- The publish step creates pr-N from the arm64 and amd64 tags, then latest from pr-N

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
