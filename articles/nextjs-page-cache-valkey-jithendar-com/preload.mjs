// Stand-in for the network: a fake fetch that serves a sitemap and pages, and records what was asked.
const NL = String.fromCharCode(10);
const xml = "<urlset><url><loc>https://example.com/</loc></url><url><loc>" + NL + "  https://example.com/a  " + NL + "</loc></url><url><loc>https://example.com/bad</loc></url><url><loc>https://example.com/c</loc></url></urlset>";
let cur = 0, max = 0;
const urls = [];
globalThis.fetch = async (u) => {
  u = String(u);
  urls.push(u);
  if (u.endsWith("/sitemap.xml")) return new Response(xml);
  cur++;
  max = Math.max(max, cur);
  await new Promise((r) => setTimeout(r, 30));
  cur--;
  return new Response("page", { status: u.endsWith("/bad") ? 500 : 200 });
};
process.on("exit", () => {
  console.error("MAX=" + max);
  console.error("URLS=" + JSON.stringify(urls));
});
