# Two-layer page cache handler with generation counter, plus the warm-up script

**31 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How We Implemented the Page Cache on jithendar.com, and How to Build Your Own](https://jithendar.com/blog/nextjs-page-cache-valkey-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/cb95c4c45cab/articles/nextjs-page-cache-valkey-jithendar-com) |
| Finished | 2026-12-26 06:05:05 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 5.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ node check.mjs
node v26.15.0
ok - the article's pending line in hit() is present in the handler file
ok - memory only: an unknown page is a miss (null)
ok - memory only: a stored page is returned
ok - memory only: revalidateTag clears the pages
ok - no Redis client is created without PAGE_CACHE_URL
ok - memory holds 500 pages; the least recently used one (k1) goes out first, a recently read one (k0) stays
ok - Redis client is made with offline queue off, 0 retries and a 150 ms command timeout
ok - server A: first visit is a miss
ok - the shared copy is stored under page:<build id>:<page key>
ok - the shared copy is gzip + v8.serialize data and keeps Map and binary data
ok - the shared copy expires after one day (EX 86400)
ok - server A: second visit is a hit
ok - server B: first visit finds the page that A rendered, via the shared layer
ok - clearing adds one to the page:gen counter
ok - server A: after clearing, the page is a miss at once
ok - server B: within about 2 seconds it notices the new number and its old pages no longer match
ok - the old key is not deleted in Valkey; it simply stops matching
ok - /q starts rendering (miss)
ok - a render that was running while the cache was cleared is not kept (neither in memory nor in Valkey)
ok - a page past its 300 seconds is still served from the cache
ok - with hit() as written, a background render that overlapped a clear is not kept
ok - with the pending line left out of hit(), the old page comes back as a cache hit after the edit
ok - a new build id does not see pages of the old build
ok - the same build id finds the page again
ok - Valkey down: a cached page is a hit from memory
ok - Valkey down: a new page is a miss (no error)
ok - Valkey down: after rendering, the new page is a hit from memory
ok - Valkey down: revalidateTag still clears this server's memory
ok - warm.mjs prints the number of pages rendered and failed
ok - warm.mjs requests two pages at a time
ok - warm.mjs reads the sitemap and requests every page path in it from the base address
all checks ok
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
