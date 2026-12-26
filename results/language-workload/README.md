# One JSON workload in Python, TypeScript and Go: time, memory and start

**Passed** in run 5.

| | |
| --- | --- |
| Article | [TypeScript vs Python and Go: When TypeScript Is the Better Choice](https://jithendar.com/blog/typescript-advantages-over-python-and-go) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/ed4785203aab/language-workload) |
| Finished | 2026-12-26 02:23:11 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 51.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py recompute out
date: 2026-12-26
system: Ubuntu 24.04.5 LTS, x86_64, 6 CPUs seen, limit 4
load before the test: 8.56
python: Python 3.12.3
typescript: Node.js v26.15.0, types stripped by Node.js
go: go version go1.27.5 linux/amd64
go build from an empty cache: 10375 ms, 4011153 bytes

Read, parse, check, add up and sort, in milliseconds
    lines  runtime    runs       p50       p95   fastest   slowest    lines/s  peak MB
     1000  python       30      2.70      3.87      1.99      6.12     370920     11.2
     1000  typescript   30      1.03      2.15      0.55      3.92     971817     71.7
     1000  go           30      1.10      1.87      0.72      1.88     905797      6.4
           the same answer in every process
    10000  python       30     26.35     49.41     21.33     51.98     379449     14.7
    10000  typescript   30      9.18     23.13      5.83     32.78    1089206    103.6
    10000  go           30     13.26     48.22      6.39     67.53     754034      9.3
           the same answer in every process
   100000  python       30    322.01    501.56    272.08    765.82     310553     41.7
   100000  typescript   30     98.78    187.58     66.52    205.35    1012381    242.3
   100000  go           30    145.52    353.88     98.19    365.22     687200     33.1
           the same answer in every process

Start to end with an empty file, in milliseconds
  python       10 starts  p50 31.9, fastest 27.4, slowest 285.2
  typescript   10 starts  p50 129.9, fastest 101.0, slowest 434.8
  go           10 starts  p50 6.5, fastest 5.1, slowest 66.0

Raw files (SHA-256)
  runs.csv    1b1a416aa1d1af5ca0e723159644d69163272db1bf04229db1a844c6770979e2
  starts.csv  916eb87501e722a4d9a261d3d30f22011571ee6d9948c88a070482d1fec45d01

One workload on one shared machine. It ranks these three programs, not the languages.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
