import subprocess, sys, os, tempfile, shutil

bad = 0


def rep(ok, what, seen=""):
    global bad
    if not ok:
        bad += 1
    print(("ok     " if ok else "NOT OK ") + what + ("" if ok else " | seen: " + seen[-400:]))


def run(cmd, d):
    try:
        p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=30)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:
        return -1, "", repr(e)


print("python", sys.version.split()[0])
print("node", subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip())

D = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
EX = []


def E(name, py, pyexp, ts, tsexp):
    EX.append((name, py, pyexp, ts, tsexp))


# Note: the code is copied from the article; only the trailing '# Output:' comments are left out and compared instead.

E("orders: paid orders and total", '''from typing import TypedDict


class Order(TypedDict):
    id: int
    status: str
    amount: int


orders: list[Order] = [
    {"id": 1, "status": "paid", "amount": 20},
    {"id": 2, "status": "pending", "amount": 15},
    {"id": 3, "status": "paid", "amount": 5},
]

paid = [order for order in orders if order["status"] == "paid"]
total = sum(order["amount"] for order in paid)
print(f"{len(paid)} paid orders, total {total}")
''', "2 paid orders, total 25", '''type Order = { id: number; status: string; amount: number };

const orders: Order[] = [
  { id: 1, status: "paid", amount: 20 },
  { id: 2, status: "pending", amount: 15 },
  { id: 3, status: "paid", amount: 5 },
];

const paid = orders.filter((order) => order.status === "paid");
const total = paid.reduce((sum, order) => sum + order.amount, 0);
console.log(`${paid.length} paid orders, total ${total}`);
''', "2 paid orders, total 25")

E("lists and arrays", '''nums = [3, 1, 2]
nums.append(4)
nums.sort()

print(nums, len(nums), nums[0], nums[-1])
print(nums[1:3])
''', "[1, 2, 3, 4] 4 1 4\n[2, 3]", '''const nums = [3, 1, 2];
nums.push(4);
nums.sort((a, b) => a - b);

console.log(nums, nums.length, nums[0], nums.at(-1));
console.log(nums.slice(1, 3));
''', "[ 1, 2, 3, 4 ] 4 1 4\n[ 2, 3 ]")

E("tuples: immutable in Python, readonly erased in TypeScript", '''point = (3, 4)
x, y = point
print(x + y, len(point))

try:
    point[0] = 10  # a type checker flags this line
except TypeError as err:
    print("TypeError:", err)
''', "7 2\nTypeError: 'tuple' object does not support item assignment", '''const point: [number, number] = [3, 4];
const [x, y] = point;
console.log(x + y, point.length);

const fixed: readonly [number, number] = [3, 4];
// @ts-expect-error: readonly is enforced by the type checker, not at runtime
fixed[0] = 10;
console.log(fixed);
''', "7 2\n[ 10, 4 ]")

E("dicts, objects and Map", '''user = {"name": "Ada", "role": "admin"}
user["email"] = "ada@example.com"
print(user["name"], len(user), "role" in user)

for key, value in user.items():
    print(key, "=", value)

counts = {1: "one"}
counts[2] = "two"
print(counts[2], len(counts), 1 in counts)
''', "Ada 3 True\nname = Ada\nrole = admin\nemail = ada@example.com\ntwo 2 True", '''const user: Record<string, string> = { name: "Ada", role: "admin" };
user["email"] = "ada@example.com";
console.log(user["name"], Object.keys(user).length, "role" in user);

for (const [key, value] of Object.entries(user)) {
  console.log(key, "=", value);
}

const counts = new Map<number, string>([[1, "one"]]);
counts.set(2, "two");
console.log(counts.get(2), counts.size, counts.has(1));
''', "Ada 3 true\nname = Ada\nrole = admin\nemail = ada@example.com\ntwo 2 true")

E("collection transformations", '''nums = [1, 2, 3, 4, 5, 6]

print([n * n for n in nums if n % 2 == 0])
print(list(map(lambda n: n * 10, nums[:2])))
print({name: len(name) for name in ["ada", "linus"]})
print(sum(nums), any(n > 5 for n in nums))
''', "[4, 16, 36]\n[10, 20]\n{'ada': 3, 'linus': 5}\n21 True", '''const nums = [1, 2, 3, 4, 5, 6];

console.log(nums.filter((n) => n % 2 === 0).map((n) => n * n));
console.log(nums.slice(0, 2).map((n) => n * 10));
console.log(Object.fromEntries(["ada", "linus"].map((name) => [name, name.length])));
console.log(nums.reduce((a, b) => a + b, 0), nums.some((n) => n > 5));
''', "[ 4, 16, 36 ]\n[ 10, 20 ]\n{ ada: 3, linus: 5 }\n21 true")

E("functions and return values (no return gives None / undefined)", '''def area(width: float, height: float) -> float:
    return width * height


def min_max(values: list[int]) -> tuple[int, int]:
    return min(values), max(values)


def log_only(message: str) -> None:
    message.upper()


print(area(3, 4))
low, high = min_max([4, 1, 9])
print(low, high)
print(log_only("hi"))  # a type checker flags this line
''', "12\n1 9\nNone", '''function area(width: number, height: number): number {
  return width * height;
}

function minMax(values: number[]): [number, number] {
  return [Math.min(...values), Math.max(...values)];
}

function logOnly(message: string): void {
  message.toUpperCase();
}

console.log(area(3, 4));
const [low, high] = minMax([4, 1, 9]);
console.log(low, high);
console.log(logOnly("hi"));
''', "12\n1 9\nundefined")

E("keyword arguments vs options object", '''def connect(host: str, *, port: int = 5432, timeout: float = 5.0, ssl: bool = True) -> str:
    return f"{host}:{port} timeout={timeout} ssl={ssl}"


print(connect("db.local", ssl=False))
''', "db.local:5432 timeout=5.0 ssl=False", '''type ConnectOptions = { port?: number; timeout?: number; ssl?: boolean };

function connect(host: string, { port = 5432, timeout = 5.0, ssl = true }: ConnectOptions = {}): string {
  return `${host}:${port} timeout=${timeout} ssl=${ssl}`;
}

console.log(connect("db.local", { ssl: false }));
''', "db.local:5432 timeout=5 ssl=false")

E("destructuring and unpacking", '''first, *rest = [1, 2, 3, 4]
print(first, rest)

a, b = 1, 2
a, b = b, a
print(a, b)

user = {"name": "Ada", "role": "admin", "team": "core"}
merged = {**user, "role": "owner"}
print(merged["name"], merged["role"])
''', "1 [2, 3, 4]\n2 1\nAda owner", '''const [first, ...rest] = [1, 2, 3, 4];
console.log(first, rest);

let a = 1;
let b = 2;
[a, b] = [b, a];
console.log(a, b);

const user = { name: "Ada", role: "admin", team: "core" };
const { name, role } = { ...user, role: "owner" };
console.log(name, role);
''', "1 [ 2, 3, 4 ]\n2 1\nAda owner")

E("classes", '''class Account:
    def __init__(self, owner: str, balance: float = 0) -> None:
        self.owner = owner
        self.balance = balance

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.balance += amount

    def __str__(self) -> str:
        return f"Account('{self.owner}', {self.balance})"


account = Account("Ada")
account.deposit(50)
print(account.balance, account)
''', "50 Account('Ada', 50)", '''class Account {
  owner: string;
  balance: number;

  constructor(owner: string, balance = 0) {
    this.owner = owner;
    this.balance = balance;
  }

  deposit(amount: number): void {
    if (amount <= 0) {
      throw new Error("amount must be positive");
    }
    this.balance += amount;
  }

  toString(): string {
    return `Account('${this.owner}', ${this.balance})`;
  }
}

const account = new Account("Ada");
account.deposit(50);
console.log(account.balance, String(account));
''', "50 Account('Ada', 50)")

E("error handling", '''def parse_port(text: str) -> int:
    port = int(text)
    if not 0 < port < 65536:
        raise ValueError(f"port out of range: {port}")
    return port


for text in ["8080", "abc", "70000"]:
    try:
        print("ok", parse_port(text))
    except ValueError as err:
        print("error", err)
''', "ok 8080\nerror invalid literal for int() with base 10: 'abc'\nerror port out of range: 70000", '''function parsePort(text: string): number {
  const port = Number(text);
  if (!Number.isInteger(port)) {
    throw new Error(`not a number: ${text}`);
  }
  if (!(port > 0 && port < 65536)) {
    throw new Error(`port out of range: ${port}`);
  }
  return port;
}

for (const text of ["8080", "abc", "70000"]) {
  try {
    console.log("ok", parsePort(text));
  } catch (err) {
    console.log("error", err instanceof Error ? err.message : String(err));
  }
}
''', "ok 8080\nerror not a number: abc\nerror port out of range: 70000")

E("async and await (time shortened not needed)", '''import asyncio


async def fetch_item(name: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return f"{name} done"


async def main() -> None:
    results = await asyncio.gather(fetch_item("a", 0.2), fetch_item("b", 0.1))
    print(", ".join(results))


asyncio.run(main())
''', "a done, b done", '''const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

async function fetchItem(name: string, delayMs: number): Promise<string> {
  await sleep(delayMs);
  return `${name} done`;
}

const results = await Promise.all([fetchItem("a", 200), fetchItem("b", 100)]);
console.log(results.join(", "));
''', "a done, b done")

E("annotations are not enforced: add('2','3')", '''def add(a: int, b: int) -> int:
    return a + b


print(add(2, 3))
print(add("2", "3"))  # a type checker flags this line
''', "5\n23", '''function add(a: number, b: number): number {
  return a + b;
}

console.log(add(2, 3));
// @ts-expect-error: TypeScript rejects strings here, but the check happens before runtime
console.log(add("2", "3"));
''', "5\n23")

E("Any versus any", '''from typing import Any


def shout(value: Any) -> str:
    return value.upper()


def shout_safe(value: object) -> str:
    if isinstance(value, str):
        return value.upper()
    return str(value)


print(shout_safe("hi"), shout_safe(42))
try:
    shout(42)
except AttributeError as err:
    print("AttributeError:", err)
''', "HI 42\nAttributeError: 'int' object has no attribute 'upper'", '''function shout(value: any): string {
  return value.toUpperCase();
}

function shoutSafe(value: unknown): string {
  if (typeof value === "string") {
    return value.toUpperCase();
  }
  return String(value);
}

console.log(shoutSafe("hi"), shoutSafe(42));
try {
  shout(42);
} catch (err) {
  console.log("TypeError:", err instanceof Error ? err.message : String(err));
}
''', "HI 42\nTypeError: value.toUpperCase is not a function")

E("dataclass vs class", '''from dataclasses import dataclass
from typing import Protocol


class HasName(Protocol):
    name: str


@dataclass
class Service:
    name: str
    port: int = 8080


@dataclass
class Person:
    name: str


def label(item: HasName) -> str:
    return item.name.upper()


service = Service("api")
print(service, label(service), label(Person("ada")))
print(service == Service("api"))
''', "Service(name='api', port=8080) API ADA\nTrue", '''interface HasName {
  name: string;
}

class Service {
  name: string;
  port: number;

  constructor(name: string, port = 8080) {
    this.name = name;
    this.port = port;
  }
}

function label(item: HasName): string {
  return item.name.toUpperCase();
}

const service = new Service("api");
console.log(JSON.stringify(service), label(service), label({ name: "ada" }));
console.log(service === new Service("api"));
''', '{"name":"api","port":8080} API ADA\nfalse')

E("truthiness", '''samples = [("0", 0), ('""', ""), ("[]", []), ("{}", {}), ("None", None), ('"0"', "0")]
for label, value in samples:
    print(label, bool(value))
''', '0 False\n"" False\n[] False\n{} False\nNone False\n"0" True', '''const samples: [string, unknown][] = [["0", 0], ['""', ""], ["[]", []], ["{}", {}], ["null", null], ['"0"', "0"]];
for (const [label, value] of samples) {
  console.log(label, Boolean(value));
}
''', '0 false\n"" false\n[] true\n{} true\nnull false\n"0" true')

E("equality and identity", '''a = [1, 2]
b = [1, 2]
c = a

print(a == b, a is b, a is c)
print(float("nan") == float("nan"))
''', "True False True\nFalse", '''const a = [1, 2];
const b = [1, 2];
const c = a;

console.log(a === b, a === c, JSON.stringify(a) === JSON.stringify(b));
console.log(Number.NaN === Number.NaN, Object.is(Number.NaN, Number.NaN));
''', "false true true\nfalse true")

E("shallow copies", '''original = {"admins": ["ada"], "authors": ["grace"]}
copy = dict(original)
copy["admins"] = ["linus"]
copy["authors"].append("alan")

print(original["admins"], original["authors"])
''', "['ada'] ['grace', 'alan']", '''const original = { admins: ["ada"], authors: ["grace"] };
const copy = { ...original };
copy.admins = ["linus"];
copy.authors.push("alan");

console.log(original.admins, original.authors);
''', "[ 'ada' ] [ 'grace', 'alan' ]")

E("mutable default arguments", '''def add_tag(tag: str, tags: list[str] = []) -> list[str]:
    tags.append(tag)
    return tags


print(add_tag("a"), add_tag("b"))


def add_tag_fixed(tag: str, tags: list[str] | None = None) -> list[str]:
    tags = [] if tags is None else tags
    tags.append(tag)
    return tags


print(add_tag_fixed("a"), add_tag_fixed("b"))
''', "['a', 'b'] ['a', 'b']\n['a'] ['b']", '''function addTag(tag: string, tags: string[] = []): string[] {
  tags.push(tag);
  return tags;
}

console.log(addTag("a"), addTag("b"));
''', "[ 'a' ] [ 'b' ]")

E("missing keys and properties", '''config = {"port": 8080, "retries": 0}

print(config.get("host"), config.get("host", "localhost"))
print(config["retries"] or 3)

try:
    config["host"]
except KeyError as err:
    print("KeyError:", err)
''', "None localhost\n3\nKeyError: 'host'", '''const config: { port: number; retries: number; host?: string } = { port: 8080, retries: 0 };

console.log(config.host, config.host ?? "localhost");
console.log(config.retries || 3, config.retries ?? 3);

const raw = JSON.parse('{"port": 8080}');
console.log(raw.hots);
''', "undefined localhost\n3 0\nundefined")

E("integer division and precision", '''print(-7 // 2, -7 % 3, int(-7 / 2))
print(0.1 + 0.2 == 0.3, abs(0.1 + 0.2 - 0.3) < 1e-9)

from decimal import Decimal

print(Decimal("0.10") + Decimal("0.20"))
''', "-4 2 -3\nFalse True\n0.30", '''console.log(Math.floor(-7 / 2), -7 % 3, Math.trunc(-7 / 2));
console.log(0.1 + 0.2 === 0.3, Math.abs(0.1 + 0.2 - 0.3) < 1e-9);
console.log((10 + 20) / 100);
''', "-4 -1 -3\nfalse true\n0.3")

E("int vs number and BigInt", '''print(2 ** 64)
print(2 ** 53 + 1)
''', "18446744073709551616\n9007199254740993", '''console.log(2 ** 64, 2n ** 64n);
console.log(2 ** 53 + 1, Number.isSafeInteger(2 ** 53 + 1));
''', "18446744073709552000 18446744073709551616n\n9007199254740992 false")

E("exceptions and rejected promises", '''import asyncio


async def fail() -> None:
    raise RuntimeError("boom")


async def main() -> None:
    try:
        await fail()
    except RuntimeError as err:
        print("caught", err)

    task = asyncio.create_task(fail())
    await asyncio.sleep(0)
    print("task:", repr(task.exception()))


asyncio.run(main())
''', "caught boom\ntask: RuntimeError('boom')", '''async function fail(): Promise<void> {
  throw new Error("boom");
}

try {
  await fail();
} catch (err) {
  console.log("caught", err instanceof Error ? err.message : String(err));
}

const [settled] = await Promise.allSettled([fail()]);
console.log("task:", settled?.status === "rejected" ? String(settled.reason) : "ok");
''', "caught boom\ntask: Error: boom")

E("JSON limitations", '''import json
from datetime import date

print(json.dumps({"id": 1, "tags": ("a", "b"), "ratio": float("nan"), "big": 2 ** 64}))
print(json.loads("12345678901234567890"))

try:
    json.dumps({"day": date(2026, 11, 3)})
except TypeError as err:
    print("TypeError:", err)
print(json.dumps({"day": date(2026, 11, 3)}, default=str))
''', '{"id": 1, "tags": ["a", "b"], "ratio": NaN, "big": 18446744073709551616}\n12345678901234567890\nTypeError: Object of type date is not JSON serializable\n{"day": "2026-11-03"}', '''const data = { id: 1, tags: ["a", "b"], ratio: Number.NaN, missing: undefined, lookup: new Map([["k", 1]]) };
console.log(JSON.stringify(data));
console.log(JSON.parse("12345678901234567890"));

try {
  JSON.stringify({ big: 2n ** 64n });
} catch (err) {
  console.log("TypeError:", err instanceof Error ? err.message : String(err));
}
console.log(JSON.stringify({ day: new Date(Date.UTC(2026, 10, 3)) }));
''', '{"id":1,"tags":["a","b"],"ratio":null,"lookup":{}}\n12345678901234567000\nTypeError: Do not know how to serialize a BigInt\n{"day":"2026-11-03T00:00:00.000Z"}')


def compare(label, path, cmd, exp):
    rc, out, err = run(cmd, D)
    got = [l.rstrip() for l in out.strip().splitlines()]
    want = exp.split("\n")
    rep(rc == 0 and got == want, label + ": output matches the article", "rc=%s out=%r err=%r want=%r" % (rc, out, err[-200:], exp))


try:
    for i, (name, py, pyexp, ts, tsexp) in enumerate(EX):
        pf = "ex%d.py" % i
        tf = "ex%d.ts" % i
        open(os.path.join(D, pf), "w").write(py)
        open(os.path.join(D, tf), "w").write(ts)
        compare("[python] " + name, pf, [sys.executable, pf], pyexp)
        compare("[typescript via node] " + name, tf, ["node", tf], tsexp)

    # Small claims made in the prose, JavaScript side
    js = '''const r = [];
r.push([10, 9, 1].sort().join());
r.push("toString" in {});
r.push(String.fromCodePoint(0x1F600).length);
r.push(5 > 3 > 1);
r.push([1, 2][-1] === undefined);
r.push(new Set([[1], [1]]).size);
r.push(Number(""));
r.push(Number.isNaN(Number("abc")));
r.push("1" == 1);
r.push(String(Math.max()));
r.push(5n / 2n === 2n);
r.push(Object.hasOwn({}, "toString"));
console.log(JSON.stringify(r));
'''
    open(os.path.join(D, "extra.mjs"), "w").write(js)
    rc, out, err = run(["node", "extra.mjs"], D)
    want = '["1,10,9",true,2,false,true,2,0,true,true,"-Infinity",true,false]'
    rep(rc == 0 and out.strip() == want, "[js] prose claims (sort as text, 'in' inherited, UTF-16 length 2, 5>3>1 false, [-1] undefined, Set identity, Number('') 0, NaN, ==, Math.max() -Infinity, 5n/2n, hasOwn)", "rc=%s out=%r err=%r" % (rc, out, err[-200:]))
finally:
    shutil.rmtree(D, ignore_errors=True)

# Small claims, Python side
rep(len(chr(0x1F600)) == 1, "[py] len of an emoji is 1", str(len(chr(0x1F600))))
try:
    {[1]}
    rep(False, "[py] list in a set raises TypeError", "no error")
except TypeError as e:
    rep(str(e) == "unhashable type: 'list'", "[py] list in a set raises TypeError: unhashable type: 'list'", str(e))
try:
    max([])
    rep(False, "[py] max([]) raises", "no error")
except ValueError:
    rep(True, "[py] max([]) raises ValueError")
m = map(lambda n: n, [1])
rep(repr(m).startswith("<map object at 0x"), "[py] printing map shows <map object at 0x...>", repr(m))
m2 = map(lambda n: n, [1, 2])
list(m2)
rep(list(m2) == [], "[py] a map read twice gives nothing the second time", "")
rep({(1, 2): "v"}[(1, 2)] == "v" and (1, 2) in {(1, 2)}, "[py] tuples are hashable and compare by value", "")
try:
    a, b = [1, 2, 3]
    rep(False, "[py] unpacking wrong count raises ValueError", "no error")
except ValueError:
    rep(True, "[py] unpacking wrong count raises ValueError")


def connect(host, *, port=1):
    return host


try:
    connect("h", prot=2)
    rep(False, "[py] misspelled keyword raises TypeError", "no error")
except TypeError as e:
    rep("unexpected keyword argument" in str(e), "[py] misspelled keyword raises TypeError 'unexpected keyword argument'", str(e))
rep(sorted([10, 9, 1]) == [1, 9, 10], "[py] numbers sort numerically", "")

print("failures:", bad)
sys.exit(1 if bad else 0)
