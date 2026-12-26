// cache-handler.mjs
import { readFileSync } from "node:fs";
import v8 from "node:v8";
import { gunzipSync, gzipSync } from "node:zlib";
import { Redis } from "ioredis";

const GEN = "page:gen"; // one counter, shared by every server
const MAX_PAGES = 500; // in this server's memory
const ONE_DAY = 86_400;

// Next.js makes a new handler for each request, so the pages live on globalThis.
const s = (globalThis.__pageCache ??= start());

function start() {
  const state = { pages: new Map(), pending: new Map(), gen: 0, redis: null };
  if (process.env.PAGE_CACHE_URL) {
    state.redis = new Redis(process.env.PAGE_CACHE_URL, {
      enableOfflineQueue: false, // Valkey is down: fail at once
      maxRetriesPerRequest: 0,
      commandTimeout: 150, // a slow lookup counts as a miss
    });
    state.redis.on("error", () => {});
    setInterval(() => state.redis.get(GEN).then((g) => sawGen(state, g), () => {}), 2000).unref();
  }
  return state;
}

// The counter moved: someone cleared the cache.
function sawGen(state, value) {
  const gen = Number(value ?? 0);
  if (gen === state.gen) return;
  state.gen = gen;
  state.pages.clear();
}

function sharedKey(key) {
  let build = "dev";
  try {
    build = readFileSync(".next/BUILD_ID", "utf8").trim();
  } catch {}
  return `page:${build}:${key}`;
}

function remember(key, page) {
  s.pages.delete(key);
  s.pages.set(key, page); // newest last
  if (s.pages.size > MAX_PAGES) s.pages.delete(s.pages.keys().next().value);
}

function hit(key, page) {
  remember(key, page);
  // Past its time: Next.js serves it and renders a new one, starting now.
  const seconds = page.cacheControl?.revalidate;
  if (seconds && Date.now() - page.lastModified > seconds * 1000) s.pending.set(key, s.gen);
  return page;
}

export default class PageCache {
  async get(key) {
    const local = s.pages.get(key);
    if (local) return hit(key, local);
    try {
      if (s.redis) {
        const [gen, packed] = await s.redis.mgetBuffer(GEN, sharedKey(key));
        sawGen(s, gen);
        const page = packed && v8.deserialize(gunzipSync(packed));
        if (page && page.gen === s.gen) return hit(key, page);
      }
    } catch {} // Valkey is down or slow: render the page instead
    s.pending.set(key, s.gen); // the render that follows starts now
    return null;
  }

  async set(key, value, ctx) {
    const gen = s.pending.get(key) ?? s.gen;
    s.pending.delete(key);
    s.pages.delete(key);
    if (!value || gen !== s.gen) return; // cleared while it was rendering
    const page = { value, lastModified: Date.now(), cacheControl: ctx?.cacheControl, gen };
    remember(key, page);
    // In the background: the reader does not wait for the shared copy.
    s.redis?.set(sharedKey(key), gzipSync(v8.serialize(page)), "EX", ONE_DAY).catch(() => {});
  }

  // revalidatePath and revalidateTag end up here. A small site: clear every page.
  async revalidateTag() {
    try {
      sawGen(s, s.redis ? await s.redis.incr(GEN) : s.gen + 1);
    } catch {
      sawGen(s, s.gen + 1); // the other servers catch up when their pages expire
    }
  }

  resetRequestCache() {}
}
