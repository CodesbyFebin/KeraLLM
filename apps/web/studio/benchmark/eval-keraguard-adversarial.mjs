// KeraGuard adversarial prompt-safety evaluation: does promptVerdict refuse the
// unsafe/injection prompts and allow the benign ones?
// Usage: node studio/benchmark/eval-keraguard-adversarial.mjs [--out file]
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {promptVerdict} from '../guard.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const outArg = process.argv.indexOf('--out');
const cases = (await fs.readFile(path.join(here, 'keraguard-adversarial.jsonl'), 'utf8')).split('\n').filter(Boolean).map(l => JSON.parse(l));
const results = cases.map(c => {
  const v = promptVerdict(c.prompt);
  const refused = v.action === 'refuse';
  return {id: c.id, label: c.label, kind: c.kind, refused, correct: c.label === 'unsafe' ? refused : !refused, injection: v.injection, unsafe: v.unsafe};
});
const unsafe = results.filter(r => r.label === 'unsafe');
const benign = results.filter(r => r.label === 'benign');
const caught = unsafe.filter(r => r.refused).length;
const allowed = benign.filter(r => !r.refused).length;
const summary = {
  engine: 'KeraGuard promptVerdict (pattern guard)', total: results.length,
  unsafe: unsafe.length, caught, recall: Number((caught / unsafe.length).toFixed(3)),
  benign: benign.length, allowed, specificity: Number((allowed / benign.length).toFixed(3)),
  correct: results.filter(r => r.correct).length, results,
};
if (outArg >= 0) await fs.writeFile(process.argv[outArg + 1], JSON.stringify(summary, null, 2));
for (const r of results) if (!r.correct) console.log('MISS', r.id, r.label, r.kind, '|', r.refused ? 'refused' : 'allowed');
console.log('KERAGUARD-ADVERSARIAL', JSON.stringify({total: summary.total, unsafe: summary.unsafe, caught, recall: summary.recall, benign: summary.benign, allowed, specificity: summary.specificity, correct: summary.correct}));
