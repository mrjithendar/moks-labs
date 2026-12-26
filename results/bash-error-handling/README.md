# Bash error handling: set -e, trap, exit codes and retries

**19 checks passed** in run 3.

| | |
| --- | --- |
| Article | [Bash Error Handling: set -e, trap and Exit Codes That Work](https://jithendar.com/blog/bash-error-handling) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/903087561212/bash-error-handling) |
| Finished | 2026-12-24 04:05:33 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 3.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
ok      article  set -e is ignored in an if test and an && list, and stops at a plain failure
ok      article  without pipefail a failing producer goes unnoticed
ok      article  with pipefail the same pipeline stops the script
ok      article  explicit-status.sh reports a failed tar and exits 1
ok      article  explicit-status.sh says not ready and exits 1
ok      article  explicit-status.sh ends with 0 when both steps work
ok      article  exit-codes.sh gives the caller its own code, 2
ok      article  cleanup.sh leaves no folder behind
ok      open     the EXIT trap also runs when set -e stops the script
ok      open     exit inside the EXIT trap replaces the status; a failing command in it does not
ok      article  partial-output.sh removes the half-written file when the producer fails
ok      article  partial-output.sh keeps the file when it worked
ok      article  err-trap.sh names the failing command and stops
ok      open     without -E the ERR trap stays silent for a failure inside a function
ok      open     the ERR trap does not fire in an if test, an && list or after !
ok      article  retry.sh fails twice, then succeeds
ok      article  retry.sh stops the script after its last attempt
ok      open     local x=$(cmd) hides the failure from set -e
ok      open     x=$(cmd) on a line of its own stops the script

Every check matches
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
