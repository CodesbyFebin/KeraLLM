// Re-score an existing benchmark result file against the current cases/scorer.
// Usage: node studio/benchmark/rescore.mjs <results.json> [--out <file>]
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {score} from './score.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const file = process.argv[2];
const outArg = process.argv.indexOf('--out');
if (!file) throw Error('results JSON path required');
const data = JSON.parse(await fs.readFile(file, 'utf8'));
const cases = (await fs.readFile(path.join(here, 'malayalam-200.jsonl'), 'utf8')).split('\n').filter(Boolean).map(l => JSON.parse(l));
const byPrompt = new Map(cases.map(c => [c.prompt, c]));
const byCategory = {};
for (const r of data.results) {
  const c = byPrompt.get(r.prompt);
  if (c) { r.id = c.id; r.category = c.category; r.check = c.check; }
  r.passed = !!score(r.response, r.check);
  r.charsPerSec = r.ms > 0 ? Number(((r.response || '').length / (r.ms / 1000)).toFixed(1)) : 0;
  const cat = (byCategory[r.category] ||= {total: 0, passed: 0});
  cat.total += 1; if (r.passed) cat.passed += 1;
}
for (const c of Object.values(byCategory)) c.accuracy = Number((c.passed / c.total).toFixed(3));
data.total = data.results.length;
data.passed = data.results.filter(r => r.passed).length;
data.accuracy = Number((data.passed / data.total).toFixed(3));
data.byCategory = byCategory;
data.rescoredAt = new Date().toISOString();
await fs.writeFile(outArg >= 0 ? process.argv[outArg + 1] : file, JSON.stringify(data, null, 2));
console.log('RESCORED', JSON.stringify({model: data.model, total: data.total, passed: data.passed, accuracy: data.accuracy, byCategory}));
