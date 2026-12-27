// Stand-ins for helpers not shown in the article.
function siteUrl() {
  return "https://example.com";
}
function localFetcher() {
  throw new Error("not used in the test");
}
function sitemapPaths(body, origin) {
  const out = [];
  for (const m of body.matchAll(/<loc>([^<]+)<\/loc>/g)) {
    if (m[1].startsWith(origin)) out.push(m[1].slice(origin.length) || "/");
  }
  return out;
}

// Copied from the article (TypeScript annotations are not present in it).
export async function warmPages(fetcher = localFetcher()) {
  const sitemap = await fetcher("/sitemap.xml");
  const paths = sitemapPaths(sitemap.body, new URL(siteUrl()).origin);
  let next = 0;
  async function worker() {
    while (next < paths.length) await fetcher(paths[next++]);
  }
  await Promise.all([worker(), worker()]);
}
