# One JSON workload in Python, TypeScript and Go: time, memory and start

**Passed** in run 6.

| | |
| --- | --- |
| Article | [Python vs Go vs TypeScript: Types, Errors, Concurrency and Shipping, Side by Side](https://jithendar.com/blog/python-vs-go-vs-typescript) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/ed4785203aab/language-workload) |
| Finished | 2026-12-26 02:24:14 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 60.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py recompute out
date: 2026-12-26
system: Ubuntu 24.04.5 LTS, x86_64, 6 CPUs seen, limit 4
load before the test: 6.94
python: Python 3.12.3
typescript: Node.js v26.15.0, types stripped by Node.js
go: go version go1.27.5 linux/amd64
go build from an empty cache: 12534 ms, 4011153 bytes

Read, parse, check, add up and sort, in milliseconds
    lines  runtime    runs       p50       p95   fastest   slowest    lines/s  peak MB
     1000  python       30      2.58      6.00      2.42      6.09     387898     11.2
     1000  typescript   30      1.08      5.78      0.77      7.58     927644     71.9
     1000  go           30      1.24      3.89      1.08      4.37     809061      6.4
           the same answer in every process
    10000  python       30     25.52     32.38     22.40     45.91     391880     14.7
    10000  typescript   30      9.11     23.67      6.17     26.73    1098056    104.7
    10000  go           30     17.75     37.90      7.62     38.51     563412      9.2
           the same answer in every process
   100000  python       30    376.88    790.71    303.33    853.41     265336     41.7
   100000  typescript   30    109.90    311.28     72.50    401.11     909943    229.2
   100000  go           30    194.69    340.22    113.70    380.08     513648     36.5
           the same answer in every process

Start to end with an empty file, in milliseconds
  python       10 starts  p50 32.4, fastest 25.3, slowest 58.7
  typescript   10 starts  p50 123.2, fastest 95.3, slowest 342.8
  go           10 starts  p50 7.8, fastest 4.1, slowest 29.4

Raw files (SHA-256)
  runs.csv    9826775a58b373fdaad580a5ebab2f7250f707b1787c81668a5d49397540a097
  starts.csv  15adebff9128e20844fe06cc3631a5b0d2780c1c1e8fffbf4ef8a05b43fbfc7a

One workload on one shared machine. It ranks these three programs, not the languages.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
