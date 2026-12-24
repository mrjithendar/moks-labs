import { readFileSync } from 'node:fs';

const budget = Number(process.env.INP_BUDGET_MS ?? 200);
const { inp } = JSON.parse(readFileSync('inp.json', 'utf8'));

if (typeof inp !== 'number' || Number.isNaN(inp)) {
  console.error('no INP value recorded');
  process.exit(2);
}

console.log(`INP ${inp} ms, budget ${budget} ms`);
process.exit(inp > budget ? 1 : 0);
