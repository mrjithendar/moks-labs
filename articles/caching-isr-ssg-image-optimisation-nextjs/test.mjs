import PageCacheHandler from "./cache-handler.mjs";

let bad = 0;
function check(name, cond, seen) {
  if (cond) console.log("ok " + name);
  else { bad++; console.log("NOT OK " + name + " -- saw: " + JSON.stringify(seen)); }
}
console.log("node " + process.version);
const state = () => globalThis.__pageCacheState;

const h = new PageCacheHandler();

// miss, then store and hit
const m = await h.get("/blog/a");
check("a first lookup is a miss (null)", m === null, m);
await h.set("/blog/a", { html: "<p>a</p>" }, { cacheControl: { revalidate: 300 } });
const hit = await h.get("/blog/a");
check("after set, get returns the value", hit && hit.value && hit.value.html === "<p>a</p>", hit);
check("hit carries lastModified (number) and cacheControl", hit && typeof hit.lastModified === "number" && hit.cacheControl && hit.cacheControl.revalidate === 300, hit);

// the store is shared between handler objects
const other = new PageCacheHandler();
const hit2 = await other.get("/blog/a");
check("a new handler object (one per request) sees the same store via globalThis", hit2 !== null && hit2.value.html === "<p>a</p>", hit2);

// one increment clears everything
await h.set("/blog/b", { html: "b" }, {});
await h.set("/blog/c", { html: "c" }, {});
const g0 = state().generation;
await h.revalidateTag();
check("revalidateTag increments the generation by exactly one", state().generation === g0 + 1, [g0, state().generation]);
const after = [await h.get("/blog/a"), await h.get("/blog/b"), await h.get("/blog/c")];
check("after one increment all three entries miss", after.every((x) => x === null), after);
check("stale entries are dropped on lookup", state().entries.size === 0, state().entries.size);

// race: a render started before a clear must not be stored
const r0 = await h.get("/race");
check("race page starts with a miss", r0 === null, r0);
await h.revalidateTag(); // edit lands while rendering
await h.set("/race", { html: "old data" }, {});
const r1 = await h.get("/race");
check("a render that finished after a clear is not stored", r1 === null, r1);

// render started after the clear is stored
await h.set("/race", { html: "new data" }, {});
const r2 = await h.get("/race");
check("a render started after the clear is stored", r2 !== null && r2.value.html === "new data", r2);

// LRU order
await h.set("a", { v: 1 }, {});
await h.set("b", { v: 2 }, {});
await h.set("c", { v: 3 }, {});
await h.get("a");
const keys = [...state().entries.keys()].filter((k) => ["a", "b", "c"].includes(k));
check("a hit moves the entry to the end (b, c, a)", JSON.stringify(keys) === JSON.stringify(["b", "c", "a"]), keys);

// null data
await h.get("/gone");
await h.set("/gone", null, {});
const gone = await h.get("/gone");
check("set with null data stores nothing", gone === null, gone);

// arithmetic from the article
const expireTime = 86_400;
const smax = 300;
check("stale-while-revalidate=86100 equals expireTime 86400 minus s-maxage 300", expireTime - smax === 86100, expireTime - smax);
const deviceSizes = [640, 750, 828, 1080, 1200, 1920];
const imageSizes = [96, 128, 256, 384];
const widths = deviceSizes.length + imageSizes.length;
check("ten widths", widths === 10, widths);
check("10 widths x 1 quality x 2 formats = 20 variants", widths * 1 * 2 === 20, widths * 2);
const pct = (kb) => Math.round((1 - kb / 860) * 100);
check("116 KB is -87 % of 860 KB", pct(116) === 87, pct(116));
check("86 KB is -90 %", pct(86) === 90, pct(86));
check("47 KB is -95 %", pct(47) === 95, pct(47));
check("9 KB is -99 %", pct(9) === 99, pct(9));
check("minimumCacheTTL 60*60*24*30 is 30 days", 60 * 60 * 24 * 30 === 30 * 86400, 60 * 60 * 24 * 30);

process.exit(bad ? 1 : 0);
