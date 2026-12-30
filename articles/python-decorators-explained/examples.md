# The examples of the article, with the output it prints

`test.py` runs each one and compares. Python 3.15 changed one line of the last output; `test.py` knows which.

```python
# first_decorator.py
def announce(func):
    print("decorating", func.__name__)

    def wrapper(name):
        print("before")
        result = func(name)
        print("after")
        return result

    return wrapper


@announce
def deploy(name):
    return f"{name} is live"


print("the file is loaded")
print(deploy("web"))
```

```text
decorating deploy
the file is loaded
before
after
web is live
```

```python
# keep_the_name.py
import functools
import inspect


def plain(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper


def careful(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper


@plain
def list_posts(limit: int = 10):
    """The newest posts."""


@careful
def list_pages(limit: int = 10):
    """The newest pages."""


for f in (list_posts, list_pages):
    print(f.__name__, inspect.signature(f), f.__doc__)
```

```text
wrapper (*args, **kwargs) None
list_pages (limit: int = 10) The newest pages.
```

```python
# count_every_call.py
import functools
from collections import Counter

ALLOWED = {"asha": {"read"}, "guest": set()}
calls = Counter()


def needs(permission):
    def decorate(func):
        @functools.wraps(func)
        def checked(user, *args):
            outcome = "error"
            try:
                if permission not in ALLOWED[user]:
                    outcome = "refused"
                    return f"{user} may not {permission}"
                answer = func(user, *args)
                outcome = "done"
                return answer
            finally:
                calls[outcome] += 1
        return checked
    return decorate


@needs("read")
def report(user, day):
    if day == "Sunday":
        raise ValueError("there is no report on Sunday")
    return f"the report for {day}"


print(report("asha", "Monday"))
print(report("guest", "Monday"))
try:
    report("asha", "Sunday")
except ValueError as error:
    print("ValueError:", error)
print(dict(calls))
```

```text
the report for Monday
guest may not read
ValueError: there is no report on Sunday
{'done': 1, 'refused': 1, 'error': 1}
```

```python
# order_matters.py
import functools

TOOLS = {}    # what a client can call
SCOPES = []   # what this client may do: nothing


def tool(func):
    TOOLS[func.__name__] = func
    return func


def protected(scope):
    def deco(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if scope not in SCOPES:
                return f"refused: needs {scope}"
            return func(*args, **kwargs)
        return wrapper
    return deco


@tool
@protected("posts:read")
def list_drafts():
    return "all my drafts"


@protected("posts:read")
@tool
def list_users():
    return "all my users"


for name, func in TOOLS.items():
    print(f"{name}: {func()}")
```

```text
list_drafts: refused: needs posts:read
list_users: all my users
```

```python
# one_decorator.py
class Catalogue:
    def __init__(self):
        self.entries = {}

    def __call__(self, scope):
        def add(func):
            self.entries[func.__name__] = (func, scope)
            return func
        return add

    def call(self, name, have):
        func, need = self.entries[name]
        return func() if need in have else f"refused: needs {need}"


tool = Catalogue()


@tool("posts:read")
def list_drafts():
    return "all my drafts"


print(tool.call("list_drafts", have=[]))
print(tool.call("list_drafts", have=["posts:read"]))

try:
    @tool()
    def list_users():
        return "all my users"
except TypeError as error:
    print("TypeError:", error)
```

```text
refused: needs posts:read
all my drafts
TypeError: Catalogue.__call__() missing 1 required positional argument: 'scope'
```

```python
# cached_settings.py
import os
from functools import lru_cache


@lru_cache
def load_settings():
    print("reading the settings")
    return {"model": os.environ["DEMO_MODEL"]}


os.environ["DEMO_MODEL"] = "small"
print(load_settings()["model"])
print(load_settings()["model"])

os.environ["DEMO_MODEL"] = "large"
print(load_settings()["model"])

load_settings.cache_clear()
print(load_settings()["model"])
```

```text
reading the settings
small
small
small
reading the settings
large
```

```python
# timed_async.py
import asyncio
import time
from contextlib import contextmanager


@contextmanager
def timer(label):
    begin = time.monotonic()
    try:
        yield
    finally:
        print(f"{label}: {time.monotonic() - begin:.1f} s")


@timer("sync function, as a decorator")
def save():
    time.sleep(0.2)


@timer("async function, as a decorator")
async def fetch():
    await asyncio.sleep(0.2)


async def fetch_with():
    with timer("async function, using with"):
        await asyncio.sleep(0.2)


save()
asyncio.run(fetch())
asyncio.run(fetch_with())
```

```text
sync function, as a decorator: 0.2 s
async function, as a decorator: 0.0 s
async function, using with: 0.2 s
```
