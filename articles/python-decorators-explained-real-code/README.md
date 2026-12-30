# Python decorators: the article's examples, and what order, caching and async functions do to them

A small test for the article [Python decorators explained](https://jithendar.com/blog/python-decorators-explained-real-code).

It runs the article's six examples from [examples.md](examples.md) and compares what they print with the output that the
article shows. Then it checks the statements around them:

- the decorator runs once, when the function is defined, and the wrapper runs on every call
- a function that registers itself below the guard is open to a client, although its own name is guarded
- `lru_cache` returns the same object, keeps 128 results unless told otherwise, and refuses a list as an argument
- a cached `async def` works only once
- a context manager used as a decorator on an `async def` times nothing before Python 3.15, and the whole call from 3.15 on

It doesn't test:

- the real MCP server or its SDK. The order mistake is shown with a small copy of the two decorators
- FastAPI, Pydantic and CrewAI, which the article only quotes
- speed. The timing example only tells 0.2 seconds from nothing

Run it with `python3 test.py`. It needs Python 3.11 or newer and nothing else.
