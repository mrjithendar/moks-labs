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
# order_matters.py
import functools

TOOLS = {}    # what a client can call
SCOPES = []   # what this client may do: nothing


def tool(func):
    TOOLS[func.__name__] = func
    return func


def guarded(scope):
    def deco(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if scope not in SCOPES:
                return f"refused: needs {scope}"
            return func(*args, **kwargs)
        return wrapper
    return deco


@tool
@guarded("posts:read")
def list_drafts():
    return "all my drafts"


@guarded("posts:read")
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
class Tools:
    def __init__(self):
        self.functions = {}
        self.scopes = {}

    def __call__(self, scope):
        def deco(func):
            name = func.__name__
            if name in self.functions:
                raise RuntimeError(f"two tools are named {name}")
            self.functions[name] = func
            self.scopes[name] = scope
            return func
        return deco

    def call(self, name, have):
        need = self.scopes[name]
        if need not in have:
            return f"refused: needs {need}"
        return self.functions[name]()


tool = Tools()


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
TypeError: Tools.__call__() missing 1 required positional argument: 'scope'
```

```python
# cached_settings.py
import os
from functools import lru_cache


@lru_cache
def get_settings():
    print("reading the settings")
    return {"model": os.environ["DEMO_MODEL"]}


os.environ["DEMO_MODEL"] = "small"
print(get_settings()["model"])
print(get_settings()["model"])

os.environ["DEMO_MODEL"] = "large"
print(get_settings()["model"])

get_settings.cache_clear()
print(get_settings()["model"])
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
# timed_stage.py
import asyncio
import time
from contextlib import contextmanager


@contextmanager
def stage(name):
    started = time.perf_counter()
    try:
        yield
    finally:
        seconds = time.perf_counter() - started
        print(f"{name}: {seconds:.1f} s")


@stage("sync function, as a decorator")
def write():
    time.sleep(0.2)


@stage("async function, as a decorator")
async def embed():
    await asyncio.sleep(0.2)


async def embed_with():
    with stage("async function, using with"):
        await asyncio.sleep(0.2)


write()
asyncio.run(embed())
asyncio.run(embed_with())
```

```text
sync function, as a decorator: 0.2 s
async function, as a decorator: 0.0 s
async function, using with: 0.2 s
```
