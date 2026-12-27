# Next.js ISR cache handler with a generation counter, and the article's numbers

Compares the commands and code of one article with what it says about them:

- A cache miss returns null and a stored entry is returned with its value, lastModified and cacheControl
- A single revalidateTag call increments the generation and clears every cached entry on its next lookup
- A render that started before a clear is not stored when it finishes (the race the article describes)
- A render that starts after a clear is stored normally
- The store lives on globalThis, so separate handler objects (one per request) share it
- A cache hit moves the entry to the end of the order, so the least recently used goes first
- Setting null data stores nothing
- stale-while-revalidate=86100 equals expireTime 86400 minus s-maxage 300
- Ten widths, one quality and two formats give at most 20 variants per image
- The image size percentages in the table match the sizes given

The files beside this one are all it runs.

Run it with `node test.mjs`. It takes about 1 minute.
