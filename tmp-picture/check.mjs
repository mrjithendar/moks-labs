// Which picture heights keep every pixel outside a small overlay unchanged? Only made-up text. Temporary.
import sharp from "sharp";
const W = 992, PX = 18;
const svg = (n, rx) => `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${56 + PX * n}"><rect width="${W}" height="${56 + PX * n}" rx="${rx}" fill="#0f172a"/><g fill="#e2e8f0" font-family="monospace" font-size="13">${Array.from({ length: n }, (_, i) => `<text x="16" y="${52 + i * PX}">made-up line ${i} ${"abc 123 ".repeat(i % 9)}</text>`).join("")}</g></svg>`;
async function changed(n, rx, flat) {
  let src = sharp(Buffer.from(svg(n, rx)), { density: 144 });
  if (flat) src = src.flatten({ background: "#0f172a" });
  const png = await src.png().toBuffer();
  const m = await sharp(png).metadata();
  const k = Math.min(1, 1600 / Math.max(m.width, m.height));
  const w = Math.round(m.width * k), h = Math.round(m.height * k);
  const a = await sharp(png).resize({ width: w, height: h, fit: "fill" }).ensureAlpha().raw().toBuffer();
  const px = Math.round(Math.min(w, Math.round(h * 16 / 9)) * 0.018), mw = px * 8, mh = Math.round(px * 1.7), pad = Math.max(4, Math.round(Math.min(w, h) * 0.02));
  const mark = await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${mw}" height="${mh}"><rect width="${mw}" height="${mh}" rx="6" fill="#0b0b0b" fill-opacity="0.25"/></svg>`)).png().toBuffer();
  const left = w - mw - pad, top = h - mh - pad;
  const b = await sharp(a, { raw: { width: w, height: h, channels: 4 } }).composite([{ input: mark, left, top }]).raw().toBuffer();
  let out = 0, inside = 0, clear = 0, max = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4, d = Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2]));
    if (x >= left && x < left + mw && y >= top && y < top + mh) inside += d;
    else if (d) { out++; max = Math.max(max, d); if (a[i + 3] < 255) clear++; }
  }
  return { out, clear, max, inside: inside / mw / mh };
}
console.log("sharp", sharp.versions.sharp, "vips", sharp.versions.vips, process.arch);
for (const [name, rx, flat] of [["round corners", 8, false], ["round corners, flattened", 8, true], ["square corners", 0, false]]) {
  const bad = [], detail = [];
  let low = 99;
  for (let n = 14; n <= 61; n++) {
    const r = await changed(n, rx, flat);
    low = Math.min(low, r.inside);
    if (r.out) { bad.push(n); detail.push(`${n}:${r.out}px,${r.clear} see-through,max ${r.max}`); }
  }
  console.log(`${name}: ${bad.length} of 48 heights change pixels outside; least change inside ${low.toFixed(1)}; ${detail.join(" | ")}`);
}
