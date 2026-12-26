# Shell scripting vs Python: every example, with its output and exit status

**93 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Shell Scripting vs Python: What They Have in Common, How They Differ, and When to Use Each](https://jithendar.com/blog/shell-scripting-vs-python) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/ed4785203aab/shell-vs-python) |
| Finished | 2026-12-26 02:03:06 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 15.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
Python 3.12.3
jq-1.7
curl 8.5.0 (x86_64-pc-linux-gnu) libcurl/8.5.0 OpenSSL/3.0.13 zlib/1.3 brotli/1.1.0 zstd/1.5.5 libidn2/2.3.7 libpsl/0.21.2 (+libidn2/2.3.7) libssh/0.10.6/openssl/zlib nghttp2/1.59.0 librtmp/2.3 OpenLDAP/2.6.10

ok      greet.sh (3 runs)
ok      greet.py (2 runs)
ok      where.sh (2 runs)
ok      where.py (2 runs)
ok      hello.sh (1 run)
ok      hello.py (1 run)
ok      vars.sh (1 run)
ok      vars.py (1 run)
ok      ask.sh (1 run)
ok      ask.py (1 run)
ok      args.sh (1 run)
ok      args.py (1 run)
ok      env.sh (3 runs)
ok      env.py (3 runs)
ok      compare.sh (3 runs)
ok      compare.py (2 runs)
ok      compare-posix.sh (2 runs)
ok      loops.sh (1 run)
ok      loops.py (1 run)
ok      functions.sh (1 run)
ok      functions.py (1 run)
ok      arrays.sh (1 run)
ok      arrays.py (1 run)
ok      lines.sh (1 run)
ok      lines.py (1 run)
ok      mkdir.sh (1 run)
ok      mkdir.py (1 run)
ok      find.sh (1 run)
ok      find.py (1 run)
ok      need.sh (1 run)
ok      need.py (1 run)
ok      grep.sh (1 run)
ok      grep.py (1 run)
ok      write.sh (1 run)
ok      write.py (1 run)
ok      json.sh (1 run)
ok      json_demo.py (1 run)
ok      status.sh (1 run)
ok      status.py (1 run)
ok      quotes.sh (1 run)
ok      quotes.py (1 run)
ok      split.sh (1 run)
ok      split.py (1 run)
ok      preserve.sh (1 run)
ok      read.sh (1 run)
ok      hyphen.sh (1 run)
ok      hyphen.py (1 run)
ok      ls-parse.sh (1 run)
ok      status-codes.sh (1 run)
ok      status_codes.py (1 run)
ok      group.sh (1 run)
ok      group.py (1 run)
ok      csv-cut.sh (1 run)
ok      csv_owner.py (1 run)
ok      readconfig.sh (3 runs)
ok      readconfig.py (3 runs)
ok      errexit-if.sh (1 run)
ok      nounset.sh (1 run)
ok      pipefail.sh (1 run)
ok      capture.sh (1 run)
ok      capture.py (1 run)
ok      run_checked.py (1 run)
ok      search.sh (2 runs)
ok      search.py (2 runs)
ok      injection.sh (1 run)
ok      injection.py (1 run)
ok      list-services.sh (2 runs)
ok      list_services.py (2 runs)
ok      flaky.sh (1 run)
ok      flaky.py (1 run)
ok      cleanup.sh (1 run)
ok      cleanup.py (1 run)
ok      term.sh (1 run)
ok      term.py (1 run)
ok      not-posix.sh (1 run)
ok      size.sh (1 run)
ok      size.py (1 run)
ok      per-line.sh (1 run)
ok      trace.sh (1 run)
ok      test_port.py (1 run)
ok      summarize.sh (3 runs)
ok      summarize.py (3 runs)
ok      health-gate.sh (1 run)
ok      replicas.sh (3 runs)
ok      replicas.py (3 runs)
ok      linecount.sh (2 runs)
ok      linecount.py (2 runs)
ok      dirsummary.sh (1 run)
ok      dirsummary.py (1 run)
ok      ports.sh (1 run)
ok      ports.py (1 run)
ok      count500.sh (1 run)
ok      count500.py (1 run)

124 runs, 0 differ from the article
Not tested: the excerpts from other repositories and the ShellCheck notes.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
