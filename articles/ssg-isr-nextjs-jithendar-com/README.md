# Generation-counter ISR cache handler and warm-up worker logic

Compares the commands and code of one article with what it says about them:

- Clearing the cache is one counter increment, and older entries stop matching
- A render that started before a clear is not stored
- A render that started after a clear is stored and served as a hit
- A get moves an entry to the most recently used end
- The store lives on globalThis, so separate handler objects share it
- Any revalidateTag call clears every page
- The warm-up requests the sitemap, then every path once, two at a time

The files beside this one are all it runs.

Run it with `node test.mjs`. It takes about 1 minute.
