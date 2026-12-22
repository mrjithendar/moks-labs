# Bash error handling

Runs the scripts of the article and compares their output and exit status with what it says: `set -e` and its
exceptions, `pipefail`, exit codes, cleanup with an `EXIT` trap, half-written files, the `ERR` trap and retries. Lines
marked `open` answer questions that the article leaves to the reader. The retry waits 0.1 seconds instead of 1.

Run it with `python3 test.py`. It takes about a second.
