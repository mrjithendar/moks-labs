# Node.js streams: peak memory of four ways to compress a file, and cancelling

**8 checks passed** in run 6.

| | |
| --- | --- |
| Article | [Node.js Streams: pipeline(), Backpressure and Web Streams](https://jithendar.com/blog/nodejs-streams-pipeline-backpressure-web-streams) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/e714ed29d070/nodejs-streams) |
| Finished | 2026-12-25 17:22:13 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 75.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ node test.mjs
Node.js v26.15.0, a 100 MB file, a destination that takes 2 ms for each chunk

peak memory  sync       358 MB   (3 runs: 357, 358, 358)
peak memory  manual     170 MB   (3 runs: 169, 170, 173)
peak memory  pipe        77 MB   (3 runs: 77, 77, 78)
peak memory  pipeline    76 MB   (3 runs: 76, 76, 78)

ok      the synchronous copy holds the file and its compressed copy (over 200 MB)
ok      'data' handlers that ignore write() pile up the file in memory (over 100 MB)
ok      pipe() stays under half of that
ok      pipeline() stays under half of that
ok      write() returns false once the stream has buffered enough
ok      and 'drain' follows when there is room again
ok      aborting the signal ends pipeline() with an AbortError and destroys the source
ok      the signal counts only as { signal }: passed bare, it is ignored

Every check matches
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
