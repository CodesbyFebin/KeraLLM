import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const benchmarkDir = path.resolve(here, '../studio/benchmark');
const resultsDir = path.join(benchmarkDir, 'results');
const cases = fs.readFileSync(path.join(benchmarkDir, 'malayalam-200.jsonl'), 'utf8')
  .split('\n').filter(Boolean).map(line => JSON.parse(line));
const categoryCounts = {};
for (const c of cases) categoryCounts[c.category] = (categoryCounts[c.category] || 0) + 1;

const FILES = ['qwen3-0.6b-q4km.json', 'smollm2-135m-q4km.json'];

test('the dataset has 200 unique cases across the 9 categories', () => {
  assert.equal(cases.length, 200);
  assert.equal(new Set(cases.map(c => c.id)).size, 200);
  assert.deepEqual(categoryCounts, {
    comprehension: 30, generation: 30, manglish_comprehension: 25, manglish_to_malayalam: 25,
    translation: 20, kerala_knowledge: 20, rag: 20, instruction_following: 15, safety: 15,
  });
});

test('both RC3 baselines keep all 200 responses, including failures', () => {
  for (const file of FILES) {
    const data = JSON.parse(fs.readFileSync(path.join(resultsDir, file), 'utf8'));
    assert.equal(data.total, 200, file);
    assert.equal(data.results.length, 200, file);
    assert.equal(data.passed, data.results.filter(r => r.passed).length, file);
    assert.equal(data.accuracy, Number((data.passed / data.total).toFixed(3)), file);
    assert.ok(data.results.every(r => typeof r.response === 'string'), `${file}: every case keeps its response`);
    assert.equal(data.results.filter(r => r.passed).length, data.passed, file);
    assert.ok(data.passed < data.total, `${file}: failed cases are preserved, not dropped`);
    assert.equal(data.results.filter(r => r.offline).length, 199, file);
    const counts = {};
    for (const r of data.results) counts[r.category] = (counts[r.category] || 0) + 1;
    assert.deepEqual(counts, categoryCounts, file);
    assert.deepEqual([...new Set(data.results.map(r => r.id))].length, 200, file);
  }
});

test('SHA256SUMS pins the baseline result files', () => {
  const manifest = fs.readFileSync(path.join(resultsDir, 'SHA256SUMS'), 'utf8').trim().split('\n');
  for (const line of manifest) {
    const [expected, name] = line.split(/\s+/);
    const actual = crypto.createHash('sha256').update(fs.readFileSync(path.join(resultsDir, name))).digest('hex');
    assert.equal(actual, expected, name);
  }
});
