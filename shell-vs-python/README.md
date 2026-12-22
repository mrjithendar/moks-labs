# Shell scripting vs Python

`examples.md` holds the runnable examples of the published article. `test.py` runs each command under them and compares
the output, the error text and the exit status with the article. `example-token` is a made-up value for the local server
in `mock_api.py`, which listens on 127.0.0.1 only. The excerpts from other repositories are **not** tested.

Run it with `python3 test.py`. It takes about ten seconds.
