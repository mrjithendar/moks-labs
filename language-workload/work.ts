// The workload in TypeScript, run by Node.js itself. node work.ts FILE WARMUPS RUNS prints the milliseconds of each timed run,
// the result and the peak memory.
import { readFileSync } from "node:fs";

type Order = { customer: string; quantity: number; cents: number };

function valid(o: unknown): o is Order {
  if (typeof o !== "object" || o === null) return false;
  const { customer, quantity, cents } = o as Record<string, unknown>;
  return (
    typeof customer === "string" && customer !== "" &&
    Number.isInteger(quantity) && (quantity as number) >= 1 && (quantity as number) <= 1000 &&
    Number.isInteger(cents) && (cents as number) >= 0 && (cents as number) <= 10_000_000
  );
}

function work(path: string): string {
  const totals = new Map<string, [number, number]>();
  let orders = 0;
  let refused = 0;
  for (const line of readFileSync(path, "utf8").split("\n")) {
    if (line === "") continue;
    let o: unknown;
    try {
      o = JSON.parse(line);
    } catch {
      refused++;
      continue;
    }
    if (!valid(o)) {
      refused++;
      continue;
    }
    orders++;
    const t = totals.get(o.customer);
    if (t) {
      t[0]++;
      t[1] += o.quantity * o.cents;
    } else totals.set(o.customer, [1, o.quantity * o.cents]);
  }
  const top = [...totals].sort(([a, x], [b, y]) => y[1] - x[1] || (a < b ? -1 : 1)).slice(0, 10);
  return JSON.stringify({ orders, refused, customers: totals.size, top: top.map(([customer, [n, cents]]) => ({ customer, orders: n, cents })) });
}

const [path, warmups, runs] = [process.argv[2]!, Number(process.argv[3]), Number(process.argv[4])];
let result = "";
const times: string[] = [];
for (let i = 0; i < warmups + runs; i++) {
  const start = process.hrtime.bigint();
  result = work(path);
  if (i >= warmups) times.push((Number(process.hrtime.bigint() - start) / 1e6).toFixed(3));
}
console.log(times.join(" "));
console.log(result);
// Peak memory in kB, as the kernel counted it.
console.log(/^VmHWM:\s+(\d+)/m.exec(readFileSync("/proc/self/status", "utf8"))![1]);
