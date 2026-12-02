// Cross-check runner for the JavaScript package (uses the committed dist/ build). See run.sh.
import { readFileSync } from 'node:fs';

const lib = await import(new URL('../../packages/javascript/dist/index.js', import.meta.url).href);
const { COUNTIES, generate, parse, validate } = lib;
const [mode, arg, ref] = process.argv.slice(2);
const lines = [];

if (mode === 'validate') {
  const data = readFileSync(arg, 'utf8').split('\n').slice(0, -1);
  for (const c of data) {
    const r = validate(c, { referenceDate: ref });
    if (!r.valid) { lines.push(`${c}|${r.error}`); continue; }
    const i = parse(c, { referenceDate: ref });
    lines.push(`${c}|OK|${i.sex}|${i.birthDate}|${i.age}|${+i.centuryInferred}|${+i.resident}|${i.county.code}|${i.sequence}|${i.controlDigit}`);
  }
} else {
  // mulberry32
  let seed = 2;
  const random = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const codes = COUNTIES.map((c) => c.code);
  for (let k = 0; k < Number(arg); k++) {
    const o = { referenceDate: ref, random, resident: k % 3 === 0, sex: k % 2 ? 'female' : 'male', minAge: k % 40, maxAge: (k % 40) + 5 + (k % 90) };
    if (k % 5 === 0) o.county = codes[k % codes.length];
    try { lines.push(generate(o)); } catch { /* invalid combination */ }
  }
}
process.stdout.write(lines.join('\n') + '\n');
