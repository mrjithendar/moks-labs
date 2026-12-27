# Generation-counter ISR cache handler and warm-up worker logic

**15 checks passed** in run 1.

| | |
| --- | --- |
| Article | [SSG and ISR in Next.js: How jithendar.com Went From Half a Second to 9 Milliseconds Per Page](https://jithendar.com/blog/ssg-isr-nextjs-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/196bdd4555d4/articles/ssg-isr-nextjs-jithendar-com) |
| Finished | 2026-12-27 06:38:14 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ node test.mjs
node v26.15.0
ok empty cache is a miss (null)
ok after set, get returns the stored value
ok cacheControl is passed back
ok a new handler object sees entries set by another (store on globalThis)
ok the state is on globalThis
ok a get moves the entry to the most recently used end
ok revalidateTag adds one to the generation
ok after a clear, every old page is a miss whatever the tag
ok stale entries are dropped on the miss
ok a render started after the clear is stored and hit
ok a render that finished after a clear is not stored
ok set with null data stores nothing
ok warm-up fetches the sitemap first
ok warm-up requests every sitemap path exactly once
ok warm-up runs two requests at a time
all checks passed
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
