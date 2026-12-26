import os, sys, subprocess, tempfile, shutil
from pathlib import Path

FAIL = 0


def check(desc, ok, seen=""):
    global FAIL
    if ok:
        print("ok", desc)
    else:
        FAIL += 1
        print("NOT OK", desc, "| seen:", repr(seen)[:300])


print("python", sys.version.split()[0])
work = Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR")))


def run(name, code, stdin=None, extra=None):
    (work / name).write_text(code)
    env = {k: v for k, v in os.environ.items() if not k.startswith("DEMO_")}
    env.update(extra or {})
    return subprocess.run([sys.executable, name], cwd=work, input=stdin, capture_output=True, text=True, timeout=30, env=env)


EXAMPLES = [
("hello.py", r'''# hello.py
name = "MOKS"
print("Hello from", name)
''', '''Hello from MOKS'''),
("indentation.py", r'''# indentation.py
pods_restarting = 3
if pods_restarting > 0:
    print("Some pods restarted")
    print("Check their logs")
print("Done")
''', '''Some pods restarted
Check their logs
Done'''),
("types_demo.py", r'''# types_demo.py
service = "checkout"        # str
replicas = 3                # int
cpu_cores = 0.5             # float
healthy = True              # bool
owner = None                # NoneType

print(type(service), type(replicas), type(cpu_cores), type(healthy), type(owner))
replicas = replicas + 1
print(f"{service} has {replicas} replicas, healthy={healthy}")
print(f"CPU per replica: {cpu_cores:.2f} cores")
''', '''<class 'str'> <class 'int'> <class 'float'> <class 'bool'> <class 'NoneType'>
checkout has 4 replicas, healthy=True
CPU per replica: 0.50 cores'''),
("conversions.py", r'''# conversions.py
minutes_text = "30"
minutes = int(minutes_text)
print(minutes * 2)
print(minutes_text * 2)
print(str(minutes) + " minutes")
print(float("1.5"), bool(""), bool("no"))
''', '''60
3030
30 minutes
1.5 False True'''),
("collections_demo.py", r'''# collections_demo.py
pods = ["cart-1", "cart-2", "catalogue-1"]
pods.append("payment-1")
print(pods[0], pods[-1], len(pods))

limits = ("500m", "512Mi")
cpu, memory = limits
print(cpu, memory)

restarts = {"cart-1": 0, "cart-2": 4}
restarts["catalogue-1"] = 1
print(restarts["cart-2"], restarts.get("payment-1", 0))

namespaces = {"shop", "moks", "shop"}
print(sorted(namespaces), "moks" in namespaces)
''', '''cart-1 payment-1 4
500m 512Mi
4 0
['moks', 'shop'] True'''),
("iterate.py", r'''# iterate.py
restarts = {"cart-1": 0, "cart-2": 4}

for name in restarts:
    print("pod:", name)

for name, count in restarts.items():
    print(f"{name} restarted {count} times")
''', '''pod: cart-1
pod: cart-2
cart-1 restarted 0 times
cart-2 restarted 4 times'''),
("conditions.py", r'''# conditions.py
restarts = 4
status = "Running"

if restarts == 0:
    print("healthy")
elif restarts < 5 and status == "Running":
    print("watch it")
else:
    print("investigate")

namespace = ""
if not namespace:
    namespace = "default"
print(namespace, status in ("Running", "Succeeded"))
''', '''watch it
default True'''),
("loops.py", r'''# loops.py
pods = {"cart-1": 0, "cart-2": 4, "catalogue-1": 2, "payment-1": 7}

for name, restarts in pods.items():
    if restarts == 0:
        continue
    if restarts > 5:
        print("stop: crash loop in", name)
        break
    print(name, "restarted", restarts, "times")

attempt = 1
while attempt <= 3:
    print("attempt", attempt)
    attempt += 1
''', '''cart-2 restarted 4 times
catalogue-1 restarted 2 times
stop: crash loop in payment-1
attempt 1
attempt 2
attempt 3'''),
("comprehensions.py", r'''# comprehensions.py
pods = {"cart-1": 0, "cart-2": 4, "catalogue-1": 2}

restarted = []
for name, count in pods.items():
    if count > 0:
        restarted.append(name)
print(restarted)

print([name for name, count in pods.items() if count > 0])
print(sorted({name.split("-")[0] for name in pods}))
''', '''['cart-2', 'catalogue-1']
['cart-2', 'catalogue-1']
['cart', 'catalogue']'''),
("functions_demo.py", r'''# functions_demo.py
def window_label(minutes, unit="minutes"):
    return f"last {minutes} {unit}"


print(window_label(30))
print(window_label(2, "hours"))
print(window_label(unit="days", minutes=7))


def show_label(minutes):
    print(f"last {minutes} minutes")


result = show_label(15)
print(result)
''', '''last 30 minutes
last 2 hours
last 7 days
last 15 minutes
None'''),
("mutable_default.py", r'''# mutable_default.py
def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags


print(add_tag("prod"))
print(add_tag("eu"))


def add_tag_fixed(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags


print(add_tag_fixed("prod"))
print(add_tag_fixed("eu"))
''', '''['prod']
['prod', 'eu']
['prod']
['eu']'''),
("files_and_json.py", r'''# files_and_json.py
import json
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "investigation.json"
    record = {"question": "Why is checkout slow?", "minutes": 30, "namespaces": ["shop"], "done": False}

    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(path.name, path.suffix, path.exists())

    with open(path, encoding="utf-8") as handle:
        loaded = json.load(handle)

    print(loaded["minutes"] + 5, loaded["done"])
    print(json.dumps({"ok": True, "owner": None}))

print(path.exists())
''', '''investigation.json .json True
35 False
{"ok": true, "owner": null}
False'''),
("common_errors.py", r'''# common_errors.py
pod = {"name": "cart-1", "restarts": "4"}

try:
    total = pod["restarts"] + 1
except TypeError as exc:
    print("TypeError:", exc)

try:
    owner = pod["owner"]
except KeyError as exc:
    print("KeyError:", exc)

try:
    minutes = int("thirty")
except ValueError as exc:
    print("ValueError:", exc)
''', '''TypeError: can only concatenate str (not "int") to str
KeyError: 'owner'
ValueError: invalid literal for int() with base 10: 'thirty' '''),
("read_restarts.py", r'''# read_restarts.py
def read_restarts(pod):
    try:
        restarts = int(pod["restarts"])
    except KeyError:
        print("no restart count reported")
        return None
    except ValueError:
        print(f"not a number: {pod['restarts']!r}")
        return None
    else:
        print("parsed cleanly")
        return restarts
    finally:
        print("checked", pod.get("name", "unknown pod"))


print(read_restarts({"name": "cart-1", "restarts": "4"}))
print(read_restarts({"name": "cart-2", "restarts": "many"}))
print(read_restarts({"name": "cart-3"}))
''', '''parsed cleanly
checked cart-1
4
not a number: 'many'
checked cart-2
None
no restart count reported
checked cart-3
None'''),
("hints_demo.py", r'''# hints_demo.py
def summarise(pods: list[str], restarts: dict[str, int], owner: str | None = None) -> str:
    total = 0
    for name in pods:
        total += restarts.get(name, 0)
    who = owner or "nobody"
    return f"{len(pods)} pods, {total} restarts, owner: {who}"


print(summarise(["cart-1", "cart-2"], {"cart-2": 4}))
print(summarise(["cart-1"], {}, owner="platform team"))
''', '''2 pods, 4 restarts, owner: nobody
1 pods, 0 restarts, owner: platform team'''),
("hints_not_enforced.py", r'''# hints_not_enforced.py
def add_minutes(start: int, extra: int) -> int:
    return start + extra


print(add_minutes(30, 15))
print(add_minutes("30", "15"))
''', '''45
3015'''),
("classes_demo.py", r'''# classes_demo.py
class Service:
    def __init__(self, name, replicas):
        self.name = name
        self.replicas = replicas

    def scale(self, count):
        self.replicas = count

    def describe(self):
        return f"{self.name}: {self.replicas} replicas"


cart = Service("cart", 2)
cart.scale(3)
print(cart.describe())
print(Service("catalogue", 2).describe())
''', '''cart: 3 replicas
catalogue: 2 replicas'''),
("decorator_demo.py", r'''# decorator_demo.py
def shout(func):
    def wrapper():
        return func().upper()
    return wrapper


@shout
def status():
    return "ok"


print(status())
''', '''OK'''),
("dataclass_demo.py", r'''# dataclass_demo.py
from dataclasses import dataclass, field


@dataclass
class Limits:
    timeout_seconds: float = 15.0
    retries: int = 2
    tags: list[str] = field(default_factory=list)


default = Limits()
fast = Limits(timeout_seconds=2.0, retries=0)
print(default)
print(fast.retries, fast == Limits(2.0, 0))
''', '''Limits(timeout_seconds=15.0, retries=2, tags=[])
0 True'''),
]

for name, code, expected in EXAMPLES:
    r = run(name, code)
    check(name + " prints exactly the output shown in the article", r.returncode == 0 and r.stdout.strip() == expected.strip(), (r.stdout, r.stderr[-200:]))

# ask.py: input is piped instead of typed, so the typed 45 is not echoed in stdout
r = run("ask.py", r'''# ask.py
minutes = input("How many minutes? ")
print(type(minutes))
seconds = int(minutes) * 60
print(f"That is {seconds} seconds.")
''', stdin="45\n")
check("ask.py: input() returns a str and 45 minutes is 2700 seconds", r.returncode == 0 and r.stdout.splitlines()[-2:] == ["<class 'str'>", "That is 2700 seconds."] and r.stdout.startswith("How many minutes? "), r.stdout)

# bad_indent.py
r = run("bad_indent.py", r'''# bad_indent.py
pods_restarting = 3
if pods_restarting > 0:
print("Some pods restarted")
''')
err = r.stderr.splitlines()
check("bad_indent.py refuses to run at all (non-zero exit, nothing printed)", r.returncode != 0 and r.stdout == "", (r.returncode, r.stdout))
check("bad_indent.py: error message is IndentationError expected an indented block after 'if' statement on line 3", bool(err) and err[-1] == "IndentationError: expected an indented block after 'if' statement on line 3", r.stderr)
check("bad_indent.py: traceback points at line 4 and shows the print line", any(l.strip().endswith("line 4") for l in err) and any(l == '    print("Some pods restarted")' for l in err), r.stderr)

# modules example
(work / "windows.py").write_text(r'''# windows.py
UNITS = {"m": 1, "h": 60, "d": 1440}


def to_minutes(amount, unit):
    return amount * UNITS[unit]


if __name__ == "__main__":
    print("running windows.py directly:", to_minutes(2, "h"))
''')
(work / "report.py").write_text(r'''# report.py
import json
from pathlib import Path

import windows
from windows import to_minutes

print(windows.to_minutes(1, "d"), to_minutes(30, "m"))
print(json.dumps({"file": Path("report.py").name, "module": windows.__name__}))
''')
env0 = {k: v for k, v in os.environ.items()}
r = subprocess.run([sys.executable, "windows.py"], cwd=work, capture_output=True, text=True, timeout=30, env=env0)
check("python3 windows.py prints 'running windows.py directly: 120'", r.stdout.strip() == "running windows.py directly: 120", (r.stdout, r.stderr[-200:]))
r = subprocess.run([sys.executable, "report.py"], cwd=work, capture_output=True, text=True, timeout=30, env=env0)
check("python3 report.py prints the two lines shown and skips the __main__ block of windows.py", r.stdout.strip() == '1440 30\n{"file": "report.py", "module": "windows"}', (r.stdout, r.stderr[-200:]))

# env_config.py
ENV_SRC = r'''# env_config.py
import os

service = os.environ.get("DEMO_SERVICE", "checkout")
timeout = float(os.environ.get("DEMO_TIMEOUT_SECONDS", "5"))
debug = os.environ.get("DEMO_DEBUG", "false").lower() == "true"
api_token = os.environ.get("DEMO_API_TOKEN")

print(f"service={service} timeout={timeout} debug={debug}")
print("token configured:", api_token is not None)
'''
r = run("env_config.py", ENV_SRC)
check("env_config.py with no variables prints the defaults", r.stdout.strip() == "service=checkout timeout=5.0 debug=False\ntoken configured: False", (r.stdout, r.stderr[-200:]))
r = run("env_config.py", ENV_SRC, extra={"DEMO_SERVICE": "cart", "DEMO_DEBUG": "true", "DEMO_API_TOKEN": "dummy-value"})
check("env_config.py with variables set prints cart / True / token configured and never the token", r.stdout.strip() == "service=cart timeout=5.0 debug=True\ntoken configured: True" and "dummy-value" not in r.stdout, (r.stdout, r.stderr[-200:]))

# '30' + 5
try:
    "30" + 5
    check("'30' + 5 raises TypeError with the stated message", False, "no error")
except TypeError as exc:
    check("'30' + 5 raises TypeError with the stated message", str(exc) == 'can only concatenate str (not "int") to str', str(exc))
check("int('30') + 5 is 35", int("30") + 5 == 35, int("30") + 5)

# ---- MOKS excerpts that can run on their own ----
# kind_of: MARKDOWN_EXT and YAML_EXT are copied from the article; CODE_EXT and DATA_EXT are not shown there, so small stand-in sets are used here.
KIND_SRC = r'''
MARKDOWN_EXT = {".md", ".markdown", ".mdx", ".rst", ".adoc", ".txt"}
YAML_EXT = {".yaml", ".yml"}
CODE_EXT = {".py", ".go", ".js"}
DATA_EXT = {".json", ".csv"}

# backend/moks/rag/chunking.py
def kind_of(path: str) -> str:
    p = path.lower()
    if p.startswith(("http://", "https://")):  # web pages are stored as Markdown-like text, whatever the URL ends in
        return "markdown"
    name = p.rsplit("/", 1)[-1]
    if name in ("dockerfile", "makefile", "jenkinsfile") or name.startswith("dockerfile."):
        return "code"
    ext = "." + name.rsplit(".", 1)[-1] if "." in name else ""
    if ext in MARKDOWN_EXT:
        return "markdown"
    if ext in YAML_EXT:
        return "yaml"
    if ext in CODE_EXT:
        return "code"
    if ext in DATA_EXT:
        return "data"
    return "text"
'''
ns = {}
exec(KIND_SRC, ns)
k = ns["kind_of"]
got = {p: k(p) for p in ["README.md", "README.MD", "deploy/values.yaml", "Dockerfile", "app.py", "notes", "https://example.com/page.bin"]}
want = {"README.md": "markdown", "README.MD": "markdown", "deploy/values.yaml": "yaml", "Dockerfile": "code", "app.py": "code", "notes": "text", "https://example.com/page.bin": "markdown"}
check("kind_of: README.md markdown, values.yaml yaml, Dockerfile and app.py code, notes text, URLs markdown, case ignored", got == want, got)

# set comprehension from config.py, wrapped in a plain class (the article shows it inside a class); the addresses are made up
SET_SRC = r'''
class S:
    bootstrap_admins = " a@example.com, ,B@example.com "

    @property
    def bootstrap_admin_set(self) -> set[str]:
        return {e.strip().lower() for e in self.bootstrap_admins.split(",") if e.strip()}
'''
ns2 = {}
exec(SET_SRC, ns2)
check("bootstrap_admin_set strips spaces, lowercases and drops empty pieces", ns2["S"]().bootstrap_admin_set == {"a@example.com", "b@example.com"}, ns2["S"]().bootstrap_admin_set)

# ConnectorError, HttpLimits, resolve_credential from connectors/base.py
BASE_SRC = r'''
import os
from dataclasses import dataclass
from typing import Any

# backend/moks/connectors/base.py
class ConnectorError(Exception):
    """A connector failure with a user-presentable message.

    kind: config | auth | unavailable | timeout | bad_request | not_found | too_large | forbidden | rate_limited
    retry_after: seconds the upstream asked us to wait (rate_limited only).
    """

    def __init__(self, kind: str, message: str, *, retryable: bool = False, retry_after: float | None = None):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.retryable = retryable
        self.retry_after = retry_after

    def __str__(self) -> str:
        return f"{self.kind}: {self.message}"


@dataclass
class HttpLimits:
    timeout_seconds: float = 15.0
    retries: int = 2
    max_response_bytes: int = 8_000_000


def resolve_credential(ref: dict[str, Any] | None) -> str | None:
    """Resolve a credential reference to its secret value. Values never leave the process:
    they are not stored in the database, logged, audited, returned by the API or put in prompts.

    {"type": "env", "name": "MOKS_CRED_X"}       -> environment variable (from a Kubernetes Secret)
    {"type": "file", "path": "prom/token"}       -> file under MOKS_CREDENTIALS_DIR (mounted Secret)
    """
    if not ref or ref.get("type") in (None, "none"):
        return None
    kind = ref.get("type")
    if kind == "env":
        name = str(ref.get("name", ""))
        if not name.startswith("MOKS_CRED_"):
            raise ConnectorError("config", "environment credential names must start with MOKS_CRED_")
        value = os.environ.get(name)
        if value is None:
            raise ConnectorError("config", f"credential environment variable {name} is not set")
        return value.strip()  # a value made with `echo` or from a file ends in a newline, which is an illegal header
    if kind == "file":
        path = resolve_credential_path(ref)
        try:
            return path.read_text().strip()
        except OSError as exc:
            raise ConnectorError("config", f"credential file {path} is not readable ({type(exc).__name__})") from None
    raise ConnectorError("config", f"unsupported credential reference type {kind!r}")
'''
ns3 = {}
exec(BASE_SRC, ns3)
# resolve_credential_path is not shown in the article; stand-in: a path under the test folder
ns3["resolve_credential_path"] = lambda ref: work / ref["path"]
CE = ns3["ConnectorError"]
e = CE("timeout", "demo did not answer", retryable=True)
check("ConnectorError str() is 'kind: message' and keeps retryable", str(e) == "timeout: demo did not answer" and e.retryable is True and e.retry_after is None, (str(e), e.retryable))
check("ConnectorError defaults to retryable=False", CE("auth", "x").retryable is False)
try:
    CE("timeout", "msg", True)
    check("ConnectorError(kind, msg, True) positional is an error", False, "accepted")
except TypeError as exc:
    check("ConnectorError(kind, msg, True) positional is an error", True)
HL = ns3["HttpLimits"]
check("HttpLimits defaults: 15.0 s, 2 retries, 8_000_000 bytes equals 8000000", (HL().timeout_seconds, HL().retries, HL().max_response_bytes) == (15.0, 2, 8000000), HL())

rc = ns3["resolve_credential"]
check("resolve_credential: None or type none gives None", rc(None) is None and rc({"type": "none"}) is None and rc({}) is None)
os.environ["MOKS_CRED_DEMO"] = "secret-value\n"
check("resolve_credential: env value has its trailing newline stripped", rc({"type": "env", "name": "MOKS_CRED_DEMO"}) == "secret-value")
os.environ["OTHER_DEMO"] = "secret-value"
try:
    rc({"type": "env", "name": "OTHER_DEMO"})
    check("resolve_credential: env name without MOKS_CRED_ prefix is refused, message has no value", False, "accepted")
except CE as exc:
    check("resolve_credential: env name without MOKS_CRED_ prefix is refused, message has no value", exc.kind == "config" and "MOKS_CRED_" in exc.message and "secret-value" not in str(exc), str(exc))
try:
    rc({"type": "env", "name": "MOKS_CRED_MISSING"})
    check("resolve_credential: unset variable raises and names the variable", False, "accepted")
except CE as exc:
    check("resolve_credential: unset variable raises and names the variable", exc.message == "credential environment variable MOKS_CRED_MISSING is not set", str(exc))
(work / "tok").write_text("file-secret\n")
check("resolve_credential: file reference is read and stripped", rc({"type": "file", "path": "tok"}) == "file-secret")
try:
    rc({"type": "file", "path": "nope"})
    check("resolve_credential: unreadable file raises 'is not readable (FileNotFoundError)'", False, "accepted")
except CE as exc:
    check("resolve_credential: unreadable file raises 'is not readable (FileNotFoundError)'", "is not readable (FileNotFoundError)" in exc.message, str(exc))
try:
    rc({"type": "x"})
    check("resolve_credential: unknown type raises 'unsupported credential reference type 'x''", False, "accepted")
except CE as exc:
    check("resolve_credential: unknown type raises 'unsupported credential reference type 'x''", exc.message == "unsupported credential reference type 'x'", str(exc))

# base_path validator body from config.py (decorators need pydantic, which is not available; the two body lines are copied into a plain function)
def norm(v):
    v = "/" + v.strip("/")
    return "" if v == "/" else v


check("base_path normaliser: 'moks/' becomes '/moks' and '/' becomes ''", norm("moks/") == "/moks" and norm("/") == "", (norm("moks/"), norm("/")))

shutil.rmtree(work, ignore_errors=True)
print("failures:", FAIL)
sys.exit(1 if FAIL else 0)
