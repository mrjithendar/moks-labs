// Runs the article's four variants on a 100 MB file, each in its own process, and its pipeline() with an AbortSignal.
import { execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createReadStream, openSync, writeSync, closeSync } from "node:fs";
import { Writable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { createGzip } from "node:zlib";

const MB = 1024 * 1024;
let failed = 0;
const check = (words, ok, seen) => {
  if (!ok) failed++;
  console.log(`${ok ? "ok    " : "NOT OK"}  ${words}${ok ? "" : `\n        seen: ${seen}`}`);
};

const SIZE = 100;
const file = openSync("big.log", "w");
for (let i = 0; i < SIZE; i++) writeSync(file, randomBytes(MB));
closeSync(file);

console.log(`Node.js ${process.version}, a ${SIZE} MB file, a destination that takes 2 ms for each chunk\n`);
const peak = {};
for (const kind of ["sync", "manual", "pipe", "pipeline"]) {
  const runs = [1, 2, 3].map(() => JSON.parse(execFileSync(process.execPath, ["variant.mjs", kind], { encoding: "utf8", timeout: 120_000 })));
  if (runs.some((r) => r.written < SIZE * MB)) check(`${kind} wrote the whole file`, false, JSON.stringify(runs));
  const all = runs.map((r) => Math.round(r.peak / MB)).sort((a, b) => a - b);
  peak[kind] = all[1];
  console.log(`peak memory  ${kind.padEnd(9)} ${String(all[1]).padStart(4)} MB   (3 runs: ${all.join(", ")})`);
}
console.log("");
check("the synchronous copy holds the file and its compressed copy (over 200 MB)", peak.sync > 2 * SIZE, peak.sync);
check("'data' handlers that ignore write() pile up the file in memory (over 100 MB)", peak.manual > SIZE, peak.manual);
check("pipe() stays under half of that", peak.pipe < peak.manual / 2, peak.pipe);
check("pipeline() stays under half of that", peak.pipeline < peak.manual / 2, peak.pipeline);

const gzip = createGzip();
let room = true;
for (let i = 0; i < 100 && room; i++) room = gzip.write(randomBytes(64 * 1024));
check("write() returns false once the stream has buffered enough", room === false, room);
const drained = new Promise((resolve) => gzip.once("drain", () => resolve(true)));
gzip.resume();
check("and 'drain' follows when there is room again", await Promise.race([drained, new Promise((r) => setTimeout(r, 5000, false))]), "no drain in 5 s");

const slow = () => new Writable({ write: (_chunk, _encoding, done) => setTimeout(done, 5) });
const stop = new AbortController();
const input = createReadStream("big.log");
setTimeout(() => stop.abort(), 100);
const name = await pipeline(input, createGzip(), slow(), { signal: stop.signal }).then(() => "finished", (e) => e.name);
check("aborting the signal ends pipeline() with an AbortError and destroys the source", name === "AbortError" && input.destroyed, `${name}, destroyed ${input.destroyed}`);
const gone = AbortSignal.abort();
const small = () => [createReadStream("test.mjs"), new Writable({ write: (_chunk, _encoding, done) => done() })];
const bare = await pipeline(...small(), gone).then(() => "finished", (e) => e.name);
const wrapped = await pipeline(...small(), { signal: gone }).then(() => "finished", (e) => e.name);
check("the signal counts only as { signal }: passed bare, it is ignored", bare === "finished" && wrapped === "AbortError", `${bare}, ${wrapped}`);

console.log(failed ? `\n${failed} of the checks differ` : "\nEvery check matches");
process.exit(failed ? 1 : 0);
