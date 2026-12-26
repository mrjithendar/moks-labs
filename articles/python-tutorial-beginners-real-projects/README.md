# Python tutorial: standalone examples and standalone-runnable MOKS excerpts print what the article says

Compares the commands and code of one article with what it says about them:

- hello, indentation, types, conversions, collections, loops, comprehensions, functions and mutable-default examples print the shown output
- bad_indent.py is refused with the IndentationError shown, pointing at line 4
- modules example: the __main__ guard runs only when the file is run directly, and import works
- files/JSON, env-config, error-handling, type-hint, class, decorator and dataclass examples print the shown output
- env_config reads strings from the environment and never prints the token
- MOKS excerpts kind_of, ConnectorError, HttpLimits, the set comprehension and resolve_credential behave as described
- '30' + 5 raises the stated TypeError and a positional True after * is rejected

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
