// warm.mjs
const base = process.argv[2] ?? "http://127.0.0.1:3000";
const xml = await (await fetch(`${base}/sitemap.xml`)).text();
const paths = [...xml.matchAll(/<loc>\s*([^<\s]+)\s*<\/loc>/g)].map((m) => new URL(m[1]).pathname);

let next = 0;
let failed = 0;
async function worker() {
  while (next < paths.length) {
    const path = paths[next++];
    const res = await fetch(base + path).catch(() => null);
    await res?.text();
    if (!res?.ok) failed++;
  }
}
await Promise.all([worker(), worker()]); // two at a time
console.log(`${paths.length} pages rendered, ${failed} failed`);
