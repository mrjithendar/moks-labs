# Next.js ISR cache handler with a generation counter, and the article's numbers

**20 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Caching a Next.js Web Application: Layers, SSG, ISR and Image Optimisation in Practice](https://jithendar.com/blog/caching-isr-ssg-image-optimisation-nextjs) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/daead1977c6e/articles/caching-isr-ssg-image-optimisation-nextjs) |
| Finished | 2026-12-27 06:36:16 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ node test.mjs
node v26.15.0
ok a first lookup is a miss (null)
ok after set, get returns the value
ok hit carries lastModified (number) and cacheControl
ok a new handler object (one per request) sees the same store via globalThis
ok revalidateTag increments the generation by exactly one
ok after one increment all three entries miss
ok stale entries are dropped on lookup
ok race page starts with a miss
ok a render that finished after a clear is not stored
ok a render started after the clear is stored
ok a hit moves the entry to the end (b, c, a)
ok set with null data stores nothing
ok stale-while-revalidate=86100 equals expireTime 86400 minus s-maxage 300
ok ten widths
ok 10 widths x 1 quality x 2 formats = 20 variants
ok 116 KB is -87 % of 860 KB
ok 86 KB is -90 %
ok 47 KB is -95 %
ok 9 KB is -99 %
ok minimumCacheTTL 60*60*24*30 is 30 days
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
