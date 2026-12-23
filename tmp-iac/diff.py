"""Temporary: where the two tools' full plans differ, and what each does with required_version by file name."""
import hashlib, json, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
out = Path(sys.argv[1])
print("plans.jsonl", hashlib.sha256((out / "plans.jsonl").read_bytes()).hexdigest())
print("parity.csv", hashlib.sha256((out / "parity.csv").read_bytes()).hexdigest())
import csv
tool_of = {(r["case"], r["step"], r["plan"]): r["tool"] for r in csv.DictReader((out / "parity.csv").open())}
steps = {}
for line in (out / "plans.jsonl").read_text().splitlines():
    p = json.loads(line); steps.setdefault((p["case"], p["step"]), {}).setdefault(tool_of[p["case"], p["step"], p["plan"]], []).append(p["does"])
MISSING = "<absent>"
def walk(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted({*a, *b}):
            yield from walk(a.get(k, MISSING), b.get(k, MISSING), f"{at}.{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for x, y in zip(a, b): yield from walk(x, y, at + "[]")
    elif a != b: yield f"{at}: terraform {json.dumps(a)} / tofu {json.dumps(b)}"
total = Counter()
for key, t in steps.items():
    assert {k: len(v) for k, v in t.items()} == {"terraform": 1, "tofu": 1}, (key, t)
    d = Counter(walk(t["terraform"][0], t["tofu"][0])); total += d
    print(key, dict(d))
print("steps", len(steps)); [print(n, x) for x, n in total.items()]
for name in ("main.tf", "main.tofu"):
    for text in (">= 1.10, < 2.0", ">= 1.14", "< 1.14", "~> 1.13.0"):
        for tool in ("terraform", "tofu"):
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / name).write_text(f'terraform {{\n  required_version = "{text}"\n}}\n')
                r = subprocess.run([tool, "init", "-no-color"], cwd=d, capture_output=True, text=True)
                print(name, text, tool, r.returncode, " ".join((r.stderr or r.stdout).split())[:260])
