// Helpers the article leaves out (it shows the class as abridged): state on globalThis, drop, sizeOf.
function pageCacheState() {
  if (!globalThis.__pageCacheState) {
    globalThis.__pageCacheState = { entries: new Map(), pending: new Map(), generation: 0 };
  }
  return globalThis.__pageCacheState;
}
function drop(s, key) {
  s.entries.delete(key);
}
function sizeOf(data) {
  return JSON.stringify(data).length;
}

// Class copied from the article (the eviction comment is a comment there too).
export default class PageCacheHandler {
  async get(key) {
    const s = pageCacheState();
    const e = s.entries.get(key);
    if (!e || e.generation !== s.generation) {
      if (e) drop(s, key);
      s.pending.set(key, s.generation); // the render after this miss starts now
      return null;
    }
    s.entries.delete(key);
    s.entries.set(key, e); // least recently used goes first
    return { lastModified: e.lastModified, value: e.value, cacheControl: e.cacheControl };
  }

  async set(key, data, ctx) {
    const s = pageCacheState();
    const started = s.pending.get(key) ?? s.generation;
    s.pending.delete(key);
    drop(s, key);
    if (data === null || started !== s.generation) return; // cleared mid-render
    s.entries.set(key, { value: data, lastModified: Date.now(), generation: s.generation,
                         cacheControl: ctx?.cacheControl, bytes: sizeOf(data) });
    // evict the least recently used entries above PAGE_CACHE_MAX_MB (64 MB)
  }

  async revalidateTag() {
    pageCacheState().generation++; // a small site: any tag clears every page
  }
}
