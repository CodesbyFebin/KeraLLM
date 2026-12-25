// System-level score: route each case through KeraRouter. Transliteration cases
// use the KeraManglish engine; every other case uses the model's recorded
// response. Usage: node system-score.mjs <cases.jsonl> <model-results.json> [--out file]
import fs from 'node:fs/promises';
import path from 'node:path';
import {transliterate} from '../transliterate.mjs';
import {route, conversionInput} from '../router.mjs';
import {score} from './score.mjs';

const [casesFile, resultsFile] = process.argv.slice(2);
const trArg = process.argv.indexOf('--translate');
const translateMap = new Map();
if (trArg >= 0) { const tr = JSON.parse(await fs.readFile(process.argv[trArg + 1], 'utf8')); for (const r of tr.results) translateMap.set(r.source, r.output); }
const outArg = process.argv.indexOf('--out');
const cases = (await fs.readFile(casesFile, 'utf8')).split('\n').filter(Boolean).map(l => JSON.parse(l));
const model = JSON.parse(await fs.readFile(resultsFile, 'utf8'));
const byPrompt = new Map(model.results.map(r => [r.prompt, r]));
const results = cases.map(c => {
  const decision = route(c.prompt, {translate: translateMap.size > 0});
  let output, source;
  if (decision.engine === 'keramanglish') { output = transliterate(conversionInput(c.prompt)); source = 'keramanglish'; }
  else if (decision.engine === 'keratranslate') { output = translateMap.get(c.prompt.split(': ').slice(1).join(': ')) ?? ''; source = 'keratranslate'; }
  else { const r = byPrompt.get(c.prompt); output = r?.response ?? ''; source = 'model'; }
  return {id: c.id, category: c.category, source, output, passed: score(output, c.check)};
});
const byCategory = {};
for (const r of results) { const c = (byCategory[r.category] ||= {total: 0, passed: 0}); c.total += 1; if (r.passed) c.passed += 1; }
for (const c of Object.values(byCategory)) c.accuracy = Number((c.passed / c.total).toFixed(3));
const passed = results.filter(r => r.passed).length;
const summary = {model: model.model, system: 'KeraRouter + KeraManglish + model', total: results.length, passed, accuracy: Number((passed / results.length).toFixed(3)), byCategory, results};
if (outArg >= 0) await fs.writeFile(process.argv[outArg + 1], JSON.stringify(summary, null, 2));
console.log('SYSTEM', JSON.stringify({total: summary.total, passed, accuracy: summary.accuracy, byCategory}));
