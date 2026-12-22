# One JSON workload in Python, TypeScript and Go

**Status:** not run yet. The files in `made-up/` are invented and only check the report program.

**Question:** how long do the same steps take in the three languages, with how much memory, and how long is the start?

**What would count against it:** answers that differ, or times that vary more between runs than between languages.

## Method

1. **The work.** Read a file with one JSON order per line, parse and check each line, add up per customer, sort, and
   write the ten largest as JSON. `work.py`, `work.ts` and `work.go` use only their standard library, written the usual
   way for each language. Node.js runs the TypeScript file itself, without a compile step.
2. **Same answer first.** 19 hand-written lines in `vectors.jsonl` (broken JSON, wrong types, limits, accents, ties)
   must give `vectors.expected.json` in all three, and so must every generated file. Otherwise nothing is timed.
3. **Time.** 1,000, 10,000 and 100,000 lines. Each process does 5 warm-up runs and 10 timed ones, in 3 separate
   processes, so 30 times per language and size. Another language goes first in each block.
4. **Start.** 10 starts per language with an empty file, from launch to exit, kept apart from the times above.

The files are made up from a fixed seed, with about 2 broken lines in 100.

## Raw files

| File | One row is |
| --- | --- |
| `runs.csv` | one process: block, position in the block, lines, runtime, fingerprint of the answer, peak memory, ten times |
| `starts.csv` | one start: trial, position, runtime, milliseconds |

p50 and p95 are measured values (nearest rank). Peak memory is `VmHWM`, the kernel's own count.

## Not tested

HTTP, databases, several requests at once, other libraries, type checking, and a compiled TypeScript bundle. How easy the
programs are to maintain isn't measured either, and lines of code are not a stand-in for it. The desktop shares its
machine and has a CPU limit, so the spread matters as much as the middle. It ranks three programs, not three languages.

## Repeat it

It needs Python 3.10 or newer, Node.js 24 or newer and Go 1.21 or newer.

```bash
python3 test.py run out         # an estimated 5 minutes
python3 test.py recompute out   # the report, from the raw files
```

## Changes

- 2026-12-22: first version, before any run.
