"""Checks one article about Python decorators: its examples, and the statements around them. See README.md."""
import asyncio
import functools
import re
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEEPS_OPEN = sys.version_info >= (3, 15)  # since 3.15 a context manager stays open until a decorated coroutine is done
failed = 0


def check(what, ok, seen=""):
    global failed
    failed += not ok
    print("ok" if ok else "NOT OK", what, "" if ok else f"| seen: {seen!r}"[:400])


print("python", sys.version.split()[0])

# ---- the examples print what the article shows
examples = re.findall(r"```python\n# (\w+\.py)\n(.*?)```\n\n```text\n(.*?)```", (HERE / "examples.md").read_text(), re.S)
check("examples.md has the seven examples", len(examples) == 7, [e[0] for e in examples])
for name, code, expected in examples:
    if name == "timed_async.py" and KEEPS_OPEN:
        expected = expected.replace("as a decorator: 0.0 s", "as a decorator: 0.2 s")
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / name).write_text(code)
        run = subprocess.run([sys.executable, name], cwd=folder, capture_output=True, text=True, timeout=60)
    check(f"{name} prints the output in the article", run.returncode == 0 and run.stdout == expected, run.stdout + run.stderr[-200:])

# ---- when the parts run
log = []


def announce(func):
    log.append("decorate")

    def wrapper(*args):
        log.append("call")
        return func(*args)
    return wrapper


@announce
def deploy(name):
    return name


check("the decorator runs at the def, before any call", log == ["decorate"], log)
deploy("a"), deploy("b")
check("after two calls the decorator ran once and the wrapper twice", log == ["decorate", "call", "call"], log)

# ---- the order of two decorators
offered = {}


def tool(func):
    offered[func.__name__] = func
    return func


def protected(scope):
    def deco(func):
        @functools.wraps(func)
        def wrapper():
            return f"refused: needs {scope}"
        return wrapper
    return deco


@protected("posts:read")
@tool
def list_users():
    return "all my users"


check("guard on top: the client's list holds the function without the check", offered["list_users"]() == "all my users", offered["list_users"]())
check("guard on top: the function's own name is refused, so a direct call hides the mistake", list_users() == "refused: needs posts:read", list_users())
passed = protected(list_users)
check("a decorator with arguments, used without brackets, takes the function as its argument", passed.__name__ == "deco", passed)


# ---- caches
@functools.lru_cache
def settings(name="x"):
    return {"name": name}


settings()["name"] = "changed by one caller"
check("every caller gets the same cached object", settings()["name"] == "changed by one caller", settings())
check("lru_cache keeps 128 results by default, cache has no limit", settings.cache_parameters()["maxsize"] == 128 and functools.cache(len).cache_parameters()["maxsize"] is None, settings.cache_parameters())
try:
    settings(["a list"])
    check("a list as an argument raises a TypeError", False)
except TypeError as error:
    check("a list as an argument raises a TypeError", True, error)


@functools.lru_cache
async def fetch():
    return 1


async def twice():
    first = await fetch()
    try:
        await fetch()
    except RuntimeError as error:
        return first, str(error)
    return first, "no error"


answer = asyncio.run(twice())
check("a cached async function works once and then fails", answer[0] == 1 and "already awaited" in answer[1], answer)

# ---- a timer on async functions
seen = {}


@contextmanager
def timer(label):
    begin = time.monotonic()
    try:
        yield
    finally:
        seen[label] = time.monotonic() - begin


@timer("decorator")
async def as_decorator():
    await asyncio.sleep(0.2)


async def with_block():
    with timer("with"):
        await asyncio.sleep(0.2)


asyncio.run(as_decorator())
asyncio.run(with_block())
check("a with block inside an async function measures the wait", seen["with"] >= 0.19, seen)
if KEEPS_OPEN:
    check("Python 3.15 or newer: the timer as a decorator on an async function measures it too", seen["decorator"] >= 0.19, seen)
else:
    check("before Python 3.15: the timer as a decorator on an async function measures nothing", seen["decorator"] < 0.05, seen)

print("all checks passed" if not failed else f"{failed} checks failed")
sys.exit(bool(failed))
