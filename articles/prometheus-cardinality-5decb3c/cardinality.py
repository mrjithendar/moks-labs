#!/usr/bin/env python3
"""Which label makes a metric expensive, and is it safe to drop? Reads one /metrics page. It changes nothing.

  curl -s http://localhost:8080/metrics | python3 cardinality.py [--targets 20] [--kib 3] [--top 5]

--targets  how many copies of this page Prometheus scrapes, such as pods
--kib      memory for one series, in KiB; measure your own, see the article
"""
import argparse
import re
import sys
from collections import Counter, defaultdict

SAMPLE = re.compile(r'([a-zA-Z_:][\w:]*)(?:\{((?:[^"}]|"(?:[^"\\]|\\.)*")*)\})?\s+\S')
LABEL = re.compile(r'([a-zA-Z_]\w*)="((?:[^"\\]|\\.)*)"')

options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
options.add_argument("--targets", type=int, default=1)
options.add_argument("--kib", type=float, default=3)
options.add_argument("--top", type=int, default=5)
options = options.parse_args()

metrics = defaultdict(set)
for line in sys.stdin:
    if not line.startswith("#") and (sample := SAMPLE.match(line)):
        metrics[sample[1]].add(frozenset(LABEL.findall(sample[2] or "")))
if not metrics:
    sys.exit("no metrics found on standard input")

total = sum(map(len, metrics.values())) * options.targets
print(f"{total} series from {options.targets} target(s), roughly {total * options.kib / 1024:.0f} MiB at {options.kib} KiB each")
for name, series in sorted(metrics.items(), key=lambda m: -len(m[1]))[:options.top]:
    print(f"\n{name}: {len(series) * options.targets} series")
    print(f"  {'LABEL':<20} {'VALUES':>7} {'SERIES WITHOUT IT':>18}  LABELDROP")
    names = {label for one in series for label, _ in one}
    rows = []
    for label in names:
        left = Counter(frozenset(pair for pair in one if pair[0] != label) for one in series)
        values = len({value for one in series for key, value in one if key == label})
        most = max(left.values())
        rows.append((len(left), label, values, "safe on this page" if most == 1 else f"wrong: merges up to {most} series into one"))
    for left, label, values, verdict in sorted(rows):
        print(f"  {label:<20} {values:>7} {left * options.targets:>18}  {verdict}")
