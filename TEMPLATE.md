# Template for a new lab

One folder per test, with a name made of a-z, 0-9 and hyphens. A pull request adds one folder and no result.

```text
my-test/
  README.md                the method, in the shape below
  lab.json                 which article, which tools, how long, which commands
  test.py                  run DIR, show DIR FILE, recompute DIR, selftest
  made-up/                 invented raw files and their report.txt; environment.txt starts with MADE-UP NUMBERS
  results/2026-12-22/      only after a real run, one folder per run
    environment.txt        date, system, limits, versions
    *.csv, *.jsonl         the raw files as the run printed them, failed trials included
    report.txt             what `test.py recompute` prints for this folder
    SHA256SUMS             every other file in this folder
```

- **`run`** stops with an error when a trial can't be compared. A surprising outcome is a result, not an error.
- **`show`** prints a raw file, because the lab desktop keeps only what a command prints: the last 20,000 characters of
  each. It refuses a longer file instead of cutting it. The last command in `lab.json` prints the report.
- **`recompute`** reads nothing but the folder it is given.
- **`selftest`** is quick, runs in CI and prints no measurement.

## The README of a lab

Copy this and fill every part. Leave a part out only by saying why.

```markdown
# The question, in a few words

**Status:** not run yet. The files in `made-up/` are invented and only check the report program.

**Question:** what a reader wants to know.

**What would count against it:** the outcome that would prove the expected answer wrong. Written before the first run.

## Method
What stays the same, what changes, how many trials, in which order, how long it warms up.

## Raw files
What one row is, and the unit of each column.

## Not tested
What a reader could wrongly conclude.

## Repeat it
The tools with their versions, and the commands.

## Changes
- 2026-12-22: first version, before any run.
```

After a run, the status becomes `**Status:** run on 2026-12-23, see [the results](results/2026-12-23/report.txt).` and a
`## Results` part says what was seen, with the number of trials and the range beside each middle value.

## Words for a number

| Word | Only when |
| --- | --- |
| Measured | it is in the raw files of a run in `results/` |
| Reported elsewhere | another source says it; name the source and its date |
| Estimated | it was worked out; show from what |
| Not run | nobody has tried yet |
| Inconclusive | it was tried, and the trials don't settle it |

A measured number in an article needs its test, date, number of trials and one limit. Results of two tests or two
machines are not mixed into one number.

## From a run to an article

These are separate steps, and each is a person's decision:

1. **Merge the test.** Someone read the code. On the lab desktop it can now be started. A test that names a draft starts
   by itself once the draft's text has rested for 15 minutes.
2. **Run it.** The desktop sends the commands and their output to the article's review page.
3. **Record it.** A pull request adds the run to `results/`. CI recomputes the report from the raw files.
4. **Review the numbers.** Someone other than the author of the text checks the article against `report.txt`.
5. **Publish.** In the site's admin.

A result is never edited. A mistake gets a new run in a new folder, and a line under Changes says what was wrong.
