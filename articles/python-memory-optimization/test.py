"""Checks what one article says about Python memory, with made-up weather readings. See README.md."""
import functools
import gc
import heapq
import os
import random
import re
import subprocess
import sys
import tempfile
import tracemalloc
import weakref
from array import array
from dataclasses import dataclass
from pathlib import Path

ROWS = 100_000
wrong = 0


def check(what, ok, seen=""):
    global wrong
    wrong += not ok
    print("ok" if ok else "NOT OK", what, f"| {seen}" if seen else "")


def traced(work, *given):
    """(result, bytes kept, bytes at the peak), as Python counts them"""
    gc.collect()
    tracemalloc.start()
    result = work(*given)
    kept, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, kept, peak


def mb(*sizes):
    return ", ".join(f"{size / 1_000_000:.2f} MB" for size in sizes)


print("python", sys.version.split()[0], "|", f"{ROWS:,} rows, MB = 1,000,000 bytes")

# ---- a file: all lines, line by line, blocks
chance = random.Random(7)
folder = tempfile.TemporaryDirectory(dir=".")
log = Path(folder.name) / "readings.txt"
log.write_text("".join(f"{i:07} hut-{chance.randrange(200):03} {chance.gauss(9, 7):.1f}\n" for i in range(ROWS)))


def degrees(line):
    return float(line.split()[2])


def whole_file():
    with open(log) as f:
        return round(sum(degrees(line) for line in f.readlines()), 1)


def one_line_at_a_time():
    with open(log) as f:
        return round(sum(degrees(line) for line in f), 1)


(a, _, high), (b, _, low) = traced(whole_file), traced(one_line_at_a_time)
check("readlines() and a loop over the file give the same sum", a == b, a)
check("the loop needs less than a tenth of the memory", low * 10 < high, mb(high, low))

with open(log, "rb") as f:
    blocks = list(iter(lambda: f.read(100_000), b""))
torn = sum(not block.endswith(b"\n") for block in blocks)
check("blocks of a fixed size cut lines in two", torn > 0, f"{torn} of {len(blocks)} blocks")


# ---- steps: lists, and generators
def with_lists():
    with open(log) as f:
        lines = [line.rstrip() for line in f]
    parts = [line.split() for line in lines]
    pairs = [(hut, float(value)) for _, hut, value in parts]
    return len([p for p in pairs if p[1] < 0])


def pairs_of(lines):
    for line in lines:
        _, hut, value = line.split()
        yield hut, float(value)


def with_generators():
    with open(log) as f:
        return sum(1 for p in pairs_of(f) if p[1] < 0)


(a, _, high), (b, _, low) = traced(with_lists), traced(with_generators)
check("lists and generators count the same frosty readings", a == b, a)
check("the generators need less than a hundredth of the memory", low * 100 < high, mb(high, low))


def coldest(how):
    with open(log) as f:
        return how(pairs_of(f))


(a, _, high), (b, _, low) = (traced(coldest, how) for how in (
    lambda pairs: sorted(pairs, key=lambda p: p[1])[:10], lambda pairs: heapq.nsmallest(10, pairs, key=lambda p: p[1])))
check("sorted() and heapq.nsmallest() find the same ten", a == b)
check("a generator inside sorted() saves nothing, a heap does", low * 20 < high, mb(high, low))


# ---- one record
class Open:
    def __init__(self, hut, minute, value):
        self.hut, self.minute, self.value = hut, minute, value


@dataclass(slots=True)
class Fixed:
    hut: str
    minute: int
    value: float


class Forgot(Fixed):
    pass


class Remembered(Fixed):
    __slots__ = ()


huts = [f"hut-{n:03}" for n in range(200)]
fields = [(huts[i % 200], 1_000 + i, i / 7) for i in range(ROWS)]


def ask_for_vars(rows):
    out = [Open(*row) for row in rows]
    for item in out:
        vars(item)
    return out


def each(work):
    """Bytes for one record, without the eight for its place in the list"""
    return round(traced(work, fields)[1] / ROWS - 8)


size = {"dict": each(lambda rows: [{"hut": h, "minute": m, "value": v} for h, m, v in rows])}
for kind in (Open, Fixed, Forgot, Remembered):
    size[kind.__name__] = each(lambda rows: [kind(*row) for row in rows])
size["after vars()"] = each(ask_for_vars)
print("bytes for one record:", size)
check("a dict is larger than an object, and an object is larger than one with slots", size["dict"] > size["Open"] > size["Fixed"])
check("a subclass without __slots__ loses the saving, one with an empty __slots__ keeps it", size["Forgot"] > size["Fixed"] + 7 and abs(size["Remembered"] - size["Fixed"]) <= 1)
if sys.version_info >= (3, 12):
    check("asking an object for vars() makes it larger", size["after vars()"] > size["Open"] + 40)
try:
    weakref.ref(Fixed("hut-001", 1, 2.0))
    refused = False
except TypeError:
    refused = True
check("an object with slots refuses a weak reference", refused)

# ---- numbers, text, slices
numbers = [traced(work)[1] for work in (lambda: [i / 7 for i in range(ROWS)], lambda: array("d", (i / 7 for i in range(ROWS))))]
check("an array of floats needs less than a third of a list", numbers[1] * 3 < numbers[0], mb(*numbers))
check('array("f") rounds: 21.37 does not come back', array("f", [21.37])[0] != 21.37, array("f", [21.37])[0])


def repeated(share):
    return [share(f"hut-{i % 200:03}") for i in range(ROWS)]


def different(share):
    return [share(f"reading-{i}") for i in range(ROWS)]


same = [traced(repeated, share)[1] for share in (lambda text: text, sys.intern)]
check("interning repeated text saves most of it", same[1] * 4 < same[0], mb(*same))
unique = [traced(different, share)[1] for share in (lambda text: text, sys.intern)]
check("interning unique text costs memory", unique[1] > unique[0], mb(*unique))

big = b"x" * 20_000_000
cut = [traced(lambda source: [source[i:i + 20_000] for i in range(0, len(big), 20_000)], source)[1] for source in (big, memoryview(big))]
check("slices of a memoryview copy nothing", cut[1] * 50 < cut[0], mb(*cut))
pinned = [traced(work)[1] for work in (lambda: memoryview(b"x" * 20_000_000)[:20_000], lambda: bytes(memoryview(b"x" * 20_000_000)[:20_000]))]
check("a small view keeps the whole original alive, a copy does not", pinned[0] > 19_000_000 and pinned[1] < 100_000, mb(*pinned))


# ---- caches and cycles
class Hut:
    @functools.lru_cache(maxsize=None)
    def summary(self):
        return 1


class CarefulHut:
    @functools.cached_property
    def summary(self):
        return 1


def still_there(kind, use):
    hut = kind()
    use(hut)
    watch = weakref.ref(hut)
    del hut
    gc.collect()
    return watch() is not None


check("lru_cache on a method keeps the object alive", still_there(Hut, lambda hut: hut.summary()))
check("cached_property does not", not still_there(CarefulHut, lambda hut: hut.summary))


class Node:
    def __init__(self, parent=None):
        self.parent, self.children, self.payload = parent, [], bytes(100_000)


def trees(link):
    for _ in range(300):
        root = Node()
        root.children = [Node(link(root)) for _ in range(3)]


cycle = [traced(trees, link)[2] for link in (lambda root: root, weakref.ref)]
check("dropped trees with a weak link to the parent never pile up", cycle[1] < 1_000_000 and cycle[1] * 5 < cycle[0], mb(*cycle))

# ---- memory that stays with the process. A fresh process, and its own numbers from Linux
STAYS = """
import gc, re, tracemalloc
def rss():
    return int(re.search(r"^VmRSS:\\s+(\\d+)", open("/proc/self/status").read(), re.M)[1]) * 1024
start = rss()
rows = [{"n": i, "text": f"row {i}"} for i in range(300_000)]
full = rss() - start
few = rows[::500]
del rows
gc.collect()
partly = rss() - start
del few
gc.collect()
print(full, partly, rss() - start)
"""
if os.path.exists("/proc/self/status"):
    full, partly, empty = map(int, subprocess.run([sys.executable, "-c", STAYS], capture_output=True, text=True, check=True, timeout=60).stdout.split())
    check("with 1 row in 500 kept, most of the memory stays with the process", partly > full * 0.8, mb(full, partly))
    check("with no row kept, it goes back", empty < full * 0.2, mb(empty))

folder.cleanup()
print("everything as the article says" if not wrong else f"{wrong} NOT OK")
sys.exit(bool(wrong))
