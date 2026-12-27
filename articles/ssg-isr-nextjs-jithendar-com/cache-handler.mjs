// Helpers (pageCacheState, drop, sizeOf) are not shown in the article; minimal stand-ins here.
// The class body is copied from the article; the eviction comment line is omitted.
function pageCacheState() {
  if (!globalThis.__pageCache) {
    globalThis.__pageCache = { entries: new Map(), pending: new Map(), generation: 0 };
  }
  return globalThis.__pageCache;
}
function drop(s, key) {
  s.entries.delete(key);
}
function sizeOf(data) {
  return JSON.stringify(data).length;
}

export default class PageCacheHandler {
  async get(key) {
    const s = pageCacheState();
    const e = s.entries.get(key);
    if (!e || e.generation !== s.generation) {
      if (e) drop(s, key);
      s.pending.set(key, s.generation); // the render that follows this miss starts now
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
    if (data === null || started !== s.generation) return; // cleared mid-render: don't keep stale HTML
    s.entries.set(key, { value: data, lastModified: Date.now(), generation: s.generation, cacheControl: ctx?.cacheControl, bytes: sizeOf(data) });
  }

  async revalidateTag() {
    pageCacheState().generation++; // a small site: any tag clears every page
  }
}

export { pageCacheState };
