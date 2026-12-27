import PageCacheHandler, { pageCacheState } from "./cache-handler.mjs";
import { warmPages } from "./warm.mjs";

console.log("node", process.version);
let failed = 0;
function check(name, cond, seen) {
  if (cond) console.log("ok " + name);
  else { failed++; console.log("NOT OK " + name + (seen !== undefined ? " -- seen: " + JSON.stringify(seen) : "")); }
}

const h = new PageCacheHandler();

// miss, then store, then hit
let r = await h.get("/a");
check("empty cache is a miss (null)", r === null, r);
await h.set("/a", { html: "A1" }, { cacheControl: { revalidate: 300 } });
r = await h.get("/a");
check("after set, get returns the stored value", r && r.value.html === "A1", r);
check("cacheControl is passed back", r && r.cacheControl && r.cacheControl.revalidate === 300, r);

// separate handler objects share the store
const h2 = new PageCacheHandler();
r = await h2.get("/a");
check("a new handler object sees entries set by another (store on globalThis)", r && r.value.html === "A1", r);
check("the state is on globalThis", globalThis.__pageCache === pageCacheState());

// LRU order
await h.set("/b", { html: "B1" }, {});
await h.get("/a");
const order = [...pageCacheState().entries.keys()];
check("a get moves the entry to the most recently used end", order.join(",") === "/b,/a", order);

// clearing = generation + 1; old entries stop matching
const g0 = pageCacheState().generation;
await h.revalidateTag("anything-at-all");
check("revalidateTag adds one to the generation", pageCacheState().generation === g0 + 1, pageCacheState().generation);
const ra = await h.get("/a");
const rb = await h.get("/b");
check("after a clear, every old page is a miss whatever the tag", ra === null && rb === null, [ra, rb]);
check("stale entries are dropped on the miss", !pageCacheState().entries.has("/a") && !pageCacheState().entries.has("/b"));

// render that follows a miss, then completes normally
await h.set("/a", { html: "A2" }, {});
r = await h.get("/a");
check("a render started after the clear is stored and hit", r && r.value.html === "A2", r);

// clear in the middle of a render
await h.get("/c");               // miss: render starts now
await h.revalidateTag("x");      // edit lands mid-render
await h.set("/c", { html: "STALE" }, {}); // render finishes with old data
r = await h.get("/c");
check("a render that finished after a clear is not stored", r === null, r);

// null data
await h.get("/d");
await h.set("/d", null, {});
check("set with null data stores nothing", !pageCacheState().entries.has("/d"));

// warm-up
const paths = ["/", "/blog", "/blog/one", "/blog/two", "/blog/three", "/tags/x", "/feed.xml"];
const body = "<urlset>" + paths.map(p => "<url><loc>https://example.com" + p + "</loc></url>").join("") + "<url><loc>https://other.test/skip</loc></url></urlset>";
const calls = [];
let inflight = 0, maxInflight = 0;
const fetcher = async (p) => {
  calls.push(p);
  inflight++;
  maxInflight = Math.max(maxInflight, inflight);
  await new Promise(res => setTimeout(res, 10));
  inflight--;
  return { body: p === "/sitemap.xml" ? body : "" };
};
await warmPages(fetcher);
check("warm-up fetches the sitemap first", calls[0] === "/sitemap.xml", calls);
const rest = calls.slice(1);
check("warm-up requests every sitemap path exactly once", rest.length === paths.length && paths.every(p => rest.filter(c => c === p).length === 1), rest);
check("warm-up runs two requests at a time", maxInflight === 2, maxInflight);

console.log(failed ? failed + " check(s) failed" : "all checks passed");
process.exit(failed ? 1 : 0);
