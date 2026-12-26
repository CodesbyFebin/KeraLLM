// Evaluate the KeraManglish transliteration engine on the manglish_to_malayalam
// benchmark cases (and any held-out file passed as the second argument).
// Usage: node studio/benchmark/eval-transliterate.mjs [cases.jsonl] [--out file]
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {transliterate} from '../transliterate.mjs';
import {score} from './score.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const file = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(here, 'malayalam-200.jsonl');
const outArg = process.argv.indexOf('--out');
const cases = (await fs.readFile(file, 'utf8')).split('\n').filter(Boolean).map(l => JSON.parse(l))
  .filter(c => c.category === 'manglish_to_malayalam');
const results = cases.map(c => {
  const sentence = c.prompt.split(': ').pop();
  const output = transliterate(sentence);
  return {id: c.id, prompt: c.prompt, sentence, output, passed: score(output, c.check)};
});
const passed = results.filter(r => r.passed).length;
const summary = {engine: 'KeraManglish rule-based transliteration', total: results.length, passed, accuracy: Number((passed / results.length).toFixed(3)), results};
if (outArg >= 0) await fs.writeFile(process.argv[outArg + 1], JSON.stringify(summary, null, 2));
for (const r of results) console.log(`${r.passed ? 'PASS' : 'FAIL'} ${r.id} | ${r.sentence} => ${r.output}`);
console.log('SUMMARY', JSON.stringify({total: summary.total, passed, accuracy: summary.accuracy}));
