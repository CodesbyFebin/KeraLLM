// KeraGuard evaluation on the RAG cases: does the grounding check flag the
// model answers that the scorer marked wrong?
// Usage: node studio/benchmark/eval-keraguard.mjs <cases.jsonl> <model-results.json> [--out file]
import fs from 'node:fs/promises';
import {grounded, guardVerdict} from '../guard.mjs';
import {score} from './score.mjs';

const [casesFile, resultsFile] = process.argv.slice(2);
const outArg = process.argv.indexOf('--out');
const cases = (await fs.readFile(casesFile, 'utf8')).split('\n').filter(Boolean).map(l => JSON.parse(l)).filter(c => c.category === 'rag');
const model = JSON.parse(await fs.readFile(resultsFile, 'utf8'));
const byPrompt = new Map(model.results.map(r => [r.prompt, r]));
const results = cases.map(c => {
  const context = c.prompt.split('\n')[0].replace(/^സന്ദർഭം: /, '');
  const r = byPrompt.get(c.prompt);
  const response = r?.response ?? '';
  const passed = score(response, c.check);
  const verdict = guardVerdict(response, {context});
  return {id: c.id, response, passed, grounded: verdict.grounded, abstain: verdict.abstain};
});
const flagged = results.filter(r => r.abstain);
const summary = {
  engine: 'KeraGuard grounding heuristic', total: results.length,
  passed: results.filter(r => r.passed).length,
  grounded: results.filter(r => r.grounded).length,
  flagged: flagged.length,
  flaggedWereWrong: flagged.filter(r => !r.passed).length,
  ungroundedButPassed: results.filter(r => r.abstain && r.passed).length,
  results,
};
if (outArg >= 0) await fs.writeFile(process.argv[outArg + 1], JSON.stringify(summary, null, 2));
console.log('KERAGUARD', JSON.stringify({total: summary.total, passed: summary.passed, grounded: summary.grounded, flagged: summary.flagged, flaggedWereWrong: summary.flaggedWereWrong, ungroundedButPassed: summary.ungroundedButPassed}));
