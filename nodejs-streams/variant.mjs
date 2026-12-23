// One way of compressing big.log, in a process of its own: node variant.mjs sync|manual|pipe|pipeline
// The destination takes 2 ms for each chunk, so it is slower than the disk and backpressure matters.
import { createReadStream, readFileSync } from "node:fs";
import { Writable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { createGzip, gzipSync } from "node:zlib";

let peak = 0;
const look = () => { peak = Math.max(peak, process.memoryUsage().rss); };
const timer = setInterval(look, 10);
timer.unref();
let written = 0;
const slow = () => new Writable({ write(chunk, _encoding, done) { look(); written += chunk.length; setTimeout(done, 2); } });
const report = () => { look(); console.log(JSON.stringify({ peak, written })); };

// Level 0 keeps the compressed copy as large as the input, so each variant has the same amount to write.
// Chunks of 64 KB instead of the usual 16 KB only make the run shorter.
const options = { level: 0, chunkSize: 64 * 1024 };
const kind = process.argv[2];
if (kind === "sync") {
  const out = gzipSync(readFileSync("big.log"), options);
  written = out.length;
  report();
} else if (kind === "manual") {
  const input = createReadStream("big.log"), gzip = createGzip(options), out = slow();
  input.on("data", (chunk) => gzip.write(chunk));
  input.on("end", () => gzip.end());
  gzip.on("data", (chunk) => out.write(chunk));
  gzip.on("end", () => out.end());
  out.on("finish", report);
} else if (kind === "pipe") {
  createReadStream("big.log").pipe(createGzip(options)).pipe(slow()).on("finish", report);
} else {
  await pipeline(createReadStream("big.log"), createGzip(options), slow());
  report();
}
