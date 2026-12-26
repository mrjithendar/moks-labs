# Python tutorial: standalone examples and standalone-runnable MOKS excerpts print what the article says

**43 checks passed** in run 4.

| | |
| --- | --- |
| Article | [Learning Python Through Real Projects: From Basics to APIs and AI Tools](https://jithendar.com/blog/python-tutorial-beginners-real-projects) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/c8adca39edf5/articles/python-tutorial-beginners-real-projects) |
| Finished | 2026-12-26 06:45:13 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok hello.py prints exactly the output shown in the article
ok indentation.py prints exactly the output shown in the article
ok types_demo.py prints exactly the output shown in the article
ok conversions.py prints exactly the output shown in the article
ok collections_demo.py prints exactly the output shown in the article
ok iterate.py prints exactly the output shown in the article
ok conditions.py prints exactly the output shown in the article
ok loops.py prints exactly the output shown in the article
ok comprehensions.py prints exactly the output shown in the article
ok functions_demo.py prints exactly the output shown in the article
ok mutable_default.py prints exactly the output shown in the article
ok files_and_json.py prints exactly the output shown in the article
ok common_errors.py prints exactly the output shown in the article
ok read_restarts.py prints exactly the output shown in the article
ok hints_demo.py prints exactly the output shown in the article
ok hints_not_enforced.py prints exactly the output shown in the article
ok classes_demo.py prints exactly the output shown in the article
ok decorator_demo.py prints exactly the output shown in the article
ok dataclass_demo.py prints exactly the output shown in the article
ok ask.py: input() returns a str and 45 minutes is 2700 seconds
ok bad_indent.py refuses to run at all (non-zero exit, nothing printed)
ok bad_indent.py: error message is IndentationError expected an indented block after 'if' statement on line 3
ok bad_indent.py: traceback points at line 4 and shows the print line
ok python3 windows.py prints 'running windows.py directly: 120'
ok python3 report.py prints the two lines shown and skips the __main__ block of windows.py
ok env_config.py with no variables prints the defaults
ok env_config.py with variables set prints cart / True / token configured and never the token
ok '30' + 5 raises TypeError with the stated message
ok int('30') + 5 is 35
ok kind_of: README.md markdown, values.yaml yaml, Dockerfile and app.py code, notes text, URLs markdown, case ignored
ok bootstrap_admin_set strips spaces, lowercases and drops empty pieces
ok ConnectorError str() is 'kind: message' and keeps retryable
ok ConnectorError defaults to retryable=False
ok ConnectorError(kind, msg, True) positional is an error
ok HttpLimits defaults: 15.0 s, 2 retries, 8_000_000 bytes equals 8000000
ok resolve_credential: None or type none gives None
ok resolve_credential: env value has its trailing newline stripped
ok resolve_credential: env name without MOKS_CRED_ prefix is refused, message has no value
ok resolve_credential: unset variable raises and names the variable
ok resolve_credential: file reference is read and stripped
ok resolve_credential: unreadable file raises 'is not readable (FileNotFoundError)'
ok resolve_credential: unknown type raises 'unsupported credential reference type 'x''
ok base_path normaliser: 'moks/' becomes '/moks' and '/' becomes ''
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
