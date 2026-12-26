import { mkdtempSync, mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import v8 from "node:v8";
import { gunzipSync } from "node:zlib";

let bad = 0;
function check(c, msg, seen = "") {
  if (c) console.log("ok - " + msg);
  else { bad++; console.log("NOT OK - " + msg + (seen ? " | seen: " + seen : "")); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
console.log("node " + process.version);

const dir = mkdtempSync(join(process.env.TMPDIR || "/tmp", "pc-"));
const handlerSrc = readFileSync(new URL("cache-handler.mjs", import.meta.url), "utf8");
writeFileSync(join(dir, "handler.mjs"), handlerSrc);
// Variant for one check: the pending line in hit() removed, to test the article's claim about it.
const pendingLine = "if (seconds && Date.now() - page.lastModified > seconds * 1000) s.pending.set(key, s.gen);";
check(handlerSrc.includes(pendingLine), "the article's pending line in hit() is present in the handler file");
writeFileSync(join(dir, "variant.mjs"), handlerSrc.replace(pendingLine, ""));

// Stand-in for the ioredis package (no packages can be installed): one shared in-memory store.
globalThis.__fake = { kv: new Map(), down: false, opts: [], sets: [] };
mkdirSync(join(dir, "node_modules/ioredis"), { recursive: true });
writeFileSync(join(dir, "node_modules/ioredis/package.json"), JSON.stringify({ name: "ioredis", type: "module", main: "index.js" }));
writeFileSync(join(dir, "node_modules/ioredis/index.js"), `
const F = globalThis.__fake;
const chk = () => { if (F.down) throw new Error("down"); };
export class Redis {
  constructor(url, opts) { F.opts.push({ url, opts }); }
  on() {}
  async get(k) { chk(); const v = F.kv.get(k); return v == null ? null : String(v); }
  async mgetBuffer(...ks) { chk(); return ks.map((k) => { const v = F.kv.get(k); if (v == null) return null; return Buffer.isBuffer(v) ? v : Buffer.from(String(v)); }); }
  async set(k, v, ...args) { chk(); F.kv.set(k, v); F.sets.push({ k, args }); return "OK"; }
  async incr(k) { chk(); const n = Number(F.kv.get(k) ?? 0) + 1; F.kv.set(k, n); return n; }
}
`);
const F = globalThis.__fake;
mkdirSync(join(dir, ".next"));
const buildFile = join(dir, ".next/BUILD_ID");
writeFileSync(buildFile, "b1\n");
process.chdir(dir);

async function load(file, tag) {
  delete globalThis.__pageCache; // each import then acts as a separate server
  const m = await import(pathToFileURL(join(dir, file)).href + "?" + tag);
  return new m.default();
}

// ---- memory only ----
delete process.env.PAGE_CACHE_URL;
const M = await load("handler.mjs", "mem");
check((await M.get("/x")) === null, "memory only: an unknown page is a miss (null)");
await M.set("/x", { html: "hello" }, { cacheControl: { revalidate: 300 } });
const gx = await M.get("/x");
check(gx && gx.value.html === "hello", "memory only: a stored page is returned");
await M.revalidateTag();
check((await M.get("/x")) === null, "memory only: revalidateTag clears the pages");
check(F.opts.length === 0, "no Redis client is created without PAGE_CACHE_URL", String(F.opts.length));
for (let i = 0; i < 500; i++) await M.set("k" + i, { html: "p" + i });
await M.get("k0"); // k0 becomes the most recently used
await M.set("k500", { html: "p500" });
const r1 = await M.get("k1"), r0 = await M.get("k0"), r2 = await M.get("k2"), r500 = await M.get("k500");
check(r1 === null && r0 && r2 && r500, "memory holds 500 pages; the least recently used one (k1) goes out first, a recently read one (k0) stays", JSON.stringify([!!r1, !!r0, !!r2, !!r500]));

// ---- two servers with a shared layer ----
process.env.PAGE_CACHE_URL = "redis://page-cache:6379";
const A = await load("handler.mjs", "a");
const B = await load("handler.mjs", "b");
const o = F.opts[0];
check(o && o.url === "redis://page-cache:6379" && o.opts.enableOfflineQueue === false && o.opts.maxRetriesPerRequest === 0 && o.opts.commandTimeout === 150, "Redis client is made with offline queue off, 0 retries and a 150 ms command timeout", JSON.stringify(o));

const value = { html: "<p>old</p>", map: new Map([["a", 1]]), buf: Buffer.from([1, 2, 3]) };
check((await A.get("/p")) === null, "server A: first visit is a miss");
await A.set("/p", value, { cacheControl: { revalidate: 300 } });
await sleep(20);
const raw = F.kv.get("page:b1:/p");
check(Buffer.isBuffer(raw), "the shared copy is stored under page:<build id>:<page key>", [...F.kv.keys()].join(","));
let dec = null;
try { dec = v8.deserialize(gunzipSync(raw)); } catch (e) { dec = null; }
check(dec && dec.value.map instanceof Map && dec.value.map.get("a") === 1 && Buffer.isBuffer(dec.value.buf) && dec.value.buf.equals(Buffer.from([1, 2, 3])) && dec.value.html === "<p>old</p>", "the shared copy is gzip + v8.serialize data and keeps Map and binary data");
const setArgs = F.sets.find((x) => x.k === "page:b1:/p");
check(setArgs && setArgs.args[0] === "EX" && setArgs.args[1] === 86400, "the shared copy expires after one day (EX 86400)", JSON.stringify(setArgs && setArgs.args));
const a2 = await A.get("/p");
check(a2 && a2.value.html === "<p>old</p>", "server A: second visit is a hit");
const b1 = await B.get("/p");
check(b1 && b1.value.html === "<p>old</p>" && b1.value.map instanceof Map, "server B: first visit finds the page that A rendered, via the shared layer");

await A.revalidateTag();
check(Number(F.kv.get("page:gen")) === 1, "clearing adds one to the page:gen counter", String(F.kv.get("page:gen")));
check((await A.get("/p")) === null, "server A: after clearing, the page is a miss at once");
await sleep(2700);
check((await B.get("/p")) === null, "server B: within about 2 seconds it notices the new number and its old pages no longer match");
check(F.kv.has("page:b1:/p"), "the old key is not deleted in Valkey; it simply stops matching");

// clear while rendering
check((await A.get("/q")) === null, "/q starts rendering (miss)");
await A.revalidateTag();
await A.set("/q", { html: "rendered-before-edit" }, { cacheControl: { revalidate: 300 } });
await sleep(20);
check((await A.get("/q")) === null && !F.kv.has("page:b1:/q"), "a render that was running while the cache was cleared is not kept (neither in memory nor in Valkey)");

// stale page re-rendered in background while a clear happens
async function stale(h, key) {
  await h.get(key);
  await h.set(key, { html: "old" }, { cacheControl: { revalidate: 300 } });
  await sleep(20);
  const real = Date.now;
  Date.now = () => real() + 301000;
  const served = await h.get(key); // past 300 s: served, and a new render starts now
  Date.now = real;
  await h.revalidateTag(); // edit saved while that background render runs
  await h.set(key, { html: "old-render" }, { cacheControl: { revalidate: 300 } });
  await sleep(20);
  return { served, after: await h.get(key) };
}
const st = await stale(A, "/s1");
check(st.served && st.served.value.html === "old", "a page past its 300 seconds is still served from the cache");
check(st.after === null, "with hit() as written, a background render that overlapped a clear is not kept", JSON.stringify(st.after && st.after.value));
const V = await load("variant.mjs", "v");
const sv = await stale(V, "/s2");
check(sv.after && sv.after.value.html === "old-render", "with the pending line left out of hit(), the old page comes back as a cache hit after the edit", JSON.stringify(sv.after && sv.after.value));

// build id
// A fresh server E first reads the current number from Valkey (a get does that). The earlier
// clears were made by other servers, so A's own number may be behind; a page stored by a
// server with an old number would correctly not match, which is not what this check is about.
const E = await load("handler.mjs", "e");
await E.get("/sync");
await E.set("/bk", { html: "build1" }, { cacheControl: { revalidate: 300 } });
await sleep(20);
writeFileSync(buildFile, "b2\n");
const D = await load("handler.mjs", "d");
check((await D.get("/bk")) === null, "a new build id does not see pages of the old build");
writeFileSync(buildFile, "b1\n");
const d2 = await D.get("/bk");
check(d2 && d2.value.html === "build1", "the same build id finds the page again", JSON.stringify(d2 && d2.value));

// Valkey down (server E, whose number is in step with Valkey)
await E.set("/d1", { html: "d1" }, { cacheControl: { revalidate: 300 } });
await sleep(20);
F.down = true;
const dd1 = await E.get("/d1");
check(dd1 && dd1.value.html === "d1", "Valkey down: a cached page is a hit from memory");
check((await E.get("/d2")) === null, "Valkey down: a new page is a miss (no error)");
await E.set("/d2", { html: "d2" }, { cacheControl: { revalidate: 300 } });
await sleep(20);
const dd2 = await E.get("/d2");
check(dd2 && dd2.value.html === "d2", "Valkey down: after rendering, the new page is a hit from memory");
await E.revalidateTag();
check((await E.get("/d1")) === null, "Valkey down: revalidateTag still clears this server's memory");
F.down = false;

// ---- warm.mjs ----
const warm = spawnSync(process.execPath, ["--import", new URL("preload.mjs", import.meta.url).href, new URL("warm.mjs", import.meta.url).pathname, "http://127.0.0.1:3000"], { encoding: "utf8", timeout: 20000 });
const out = (warm.stdout || "").trim();
const errLines = (warm.stderr || "").split("\n");
const maxLine = errLines.find((l) => l.startsWith("MAX=")) || "";
const urlLine = errLines.find((l) => l.startsWith("URLS=")) || "URLS=[]";
let urls = [];
try { urls = JSON.parse(urlLine.slice(5)); } catch (e) {}
check(out === "4 pages rendered, 1 failed", "warm.mjs prints the number of pages rendered and failed", out + " / " + (warm.stderr || "").slice(0, 300));
check(maxLine === "MAX=2", "warm.mjs requests two pages at a time", maxLine);
check(urls.includes("http://127.0.0.1:3000/sitemap.xml") && ["/", "/a", "/bad", "/c"].every((p) => urls.includes("http://127.0.0.1:3000" + p)), "warm.mjs reads the sitemap and requests every page path in it from the base address", urlLine);

console.log(bad ? bad + " check(s) NOT OK" : "all checks ok");
process.exit(bad ? 1 : 0);
