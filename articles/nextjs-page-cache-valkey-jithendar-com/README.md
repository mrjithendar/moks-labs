# Two-layer page cache handler with generation counter, plus the warm-up script

Compares the commands and code of one article with what it says about them:

- Memory layer: a stored page is returned, and the least recently used page is dropped past 500 pages
- Without PAGE_CACHE_URL no Redis client is created and revalidateTag clears the memory
- The Redis client is created with offline queue off, 0 retries per request and a 150 ms command timeout
- The shared copy is stored under page:<build id>:<key>, as gzipped v8.serialize data (Maps and Buffers survive), with a one-day expiry
- A second server finds a page another server rendered, taken from the shared layer
- Clearing increments page:gen; another server drops its pages within about 2 seconds, and the old keys stay in Valkey but no longer match
- A render that was running while the cache was cleared is not stored
- A background render of a stale page that was running during a clear is not stored; without the pending line in hit() the old page comes back as a hit
- A new build id uses a different set of keys
- With Valkey down, cached pages are still served from memory, new pages are a miss and then a hit from memory, and revalidateTag still clears local memory
- warm.mjs reads the sitemap, requests every page two at a time and prints the count and failures

The files beside this one are all it runs.

Run it with `node check.mjs`. It takes about 1 minute.
