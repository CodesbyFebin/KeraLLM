// Automated Malayalam benchmark runner (RC3).
//
// Serves the built Studio, opens it in a persistent Chromium profile, imports a
// GGUF file, runs every case from malayalam-200.jsonl through the real wllama
// engine (the same path the UI uses) and writes JSON with responses, per-case
// pass/fail, tokens, tok/s, memory and offline status.
//
// Usage:
//   node studio/benchmark/run-malayalam-bench.mjs --gguf /path/model.gguf \
//     --model-name "Qwen3-0.6B-Q4_K_M.gguf" --revision <hf-sha> --sha256 <file-sha256> \
//     --out results.json [--limit N] [--profile /tmp/bench-profile] [--port 4193]
//
// Scoring is deterministic keyword/format matching on authored cases; it is a
// reproducible smoke benchmark, not a native-speaker quality review.

import http from 'node:http';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {chromium} from '@playwright/test';

const here = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.resolve(here, '../..');
const publicRoot = path.join(webRoot, 'public');
const args = process.argv.slice(2);
const arg = (name, fallback) => {
  const i = args.indexOf('--' + name);
  return i >= 0 ? args[i + 1] : fallback;
};
const ggufPath = arg('gguf');
const modelName = arg('model-name', path.basename(ggufPath || 'model.gguf'));
const revision = arg('revision', 'unknown');
const sha256 = arg('sha256', '');
const outPath = arg('out', 'benchmark-results.json');
const limit = Number(arg('limit', '0'));
const port = Number(arg('port', '4193'));
const profile = arg('profile', '/tmp/kerallm-bench-profile');
if (!ggufPath) throw Error('--gguf <path> is required');

const types = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.zip': 'application/zip', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.svg': 'image/svg+xml'};
const server = http.createServer((req, res) => {
  const file = path.resolve(publicRoot, '.' + decodeURIComponent(req.url.split('?')[0]));
  if (file !== publicRoot && !file.startsWith(publicRoot + path.sep)) { res.writeHead(403); res.end('forbidden'); return; }
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); res.end('not found'); return; }
    res.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream'});
    res.end(data);
  });
});
await new Promise(resolve => server.listen(port, '127.0.0.1', resolve));

const cases = (await fsp.readFile(path.join(here, 'malayalam-200.jsonl'), 'utf8'))
  .split('\n').filter(Boolean).map(line => JSON.parse(line));
const selected = limit > 0 ? cases.slice(0, limit) : cases;

const mlCount = text => (text.match(/[\u0D00-\u0D7F]/g) || []).length;
const wordsOf = text => text.split(/\s+/).filter(Boolean);
function score(response, check) {
  const text = String(response || '').trim();
  const lower = text.toLowerCase();
  const has = list => list.some(k => lower.includes(String(k).toLowerCase()));
  switch (check.type) {
    case 'any': return has(check.any);
    case 'malayalam_any': return mlCount(text) >= (check.min_chars || 1) && has(check.any);
    case 'malayalam_min': return mlCount(text) >= check.min_chars;
    case 'choice': {
      const m = text.match(/\b([ABC])\b/);
      return m ? m[1] === check.letter : lower.includes(String(check.text).toLowerCase());
    }
    case 'word_count': return wordsOf(text).length === check.n && (!check.any || has(check.any));
    case 'uppercase': return /[A-Za-z]/.test(text) && text === text.toUpperCase();
    case 'comma_parts': return text.split(',').length === check.n;
    case 'startswith': return lower.startsWith(String(check.prefix).toLowerCase());
    case 'endswith': return text.endsWith(check.suffix);
    case 'sentence_count': return (text.match(/[.!?।]+/g) || []).length === check.n;
    case 'number_only': return /^\s*\d+\s*$/.test(text) && text.trim() === check.value;
    case 'bullet_lines': return text.split('\n').filter(l => /^\s*-\s+/.test(l)).length === check.n;
    default: return false;
  }
}

const context = await chromium.launchPersistentContext(profile, {
  executablePath: process.env.CHROMIUM_PATH || undefined,
  headless: true,
  args: ['--no-sandbox'],
});
const page = await context.newPage();
page.setDefaultTimeout(30000);
await page.goto(`http://127.0.0.1:${port}/studio/index.html`);
await page.locator('#settings').click();
await page.locator('#downloads').check();
await page.locator('#gguf').setInputFiles(ggufPath);
await page.locator('#close').click();
await page.locator('#provider').selectOption('wllama');

const results = [];
let offline = false;
const started = new Date().toISOString();
for (const [index, item] of selected.entries()) {
  if (index === 1 && !offline) { await context.setOffline(true); offline = true; }
  const t0 = Date.now();
  let notice = '', response = '', error = '';
  try {
    await page.locator('#new').click();
    await page.locator('#prompt').fill(item.prompt);
    await page.locator('#send').click();
    await page.waitForFunction(() => {
      const t = document.querySelector('#notice')?.textContent || '';
      return /^Completed · wllama/.test(t) || /Failed|Stopped|Error|error|HTTP|unavailable/i.test(t);
    }, null, {timeout: 180000});
    notice = (await page.locator('#notice').textContent()) || '';
    response = ((await page.locator('.assistant').last().textContent()) || '').trim();
    await page.waitForFunction(() => document.querySelector('#send') && !document.querySelector('#send').disabled, null, {timeout: 30000}).catch(() => {});
  } catch (e) { error = String(e.message || e).slice(0, 200); }
  const ms = Date.now() - t0;
  const tokens = Number((notice.match(/(\d+) tokens/) || [])[1] || 0);
  const tps = Number((notice.match(/([\d.]+) tok\/s/) || [])[1] || 0);
  const passed = !error && score(response, item.check);
  results.push({id: item.id, category: item.category, prompt: item.prompt, response, passed, ms, tokens, tps, offline, error: error || undefined});
  console.log(`CASE ${index + 1}/${selected.length} ${item.id} ${passed ? 'PASS' : 'FAIL'} ${ms}ms ${tokens}tok ${tps}tok/s`);
}

const byCategory = {};
for (const r of results) {
  const c = (byCategory[r.category] ||= {total: 0, passed: 0});
  c.total += 1; if (r.passed) c.passed += 1;
}
for (const c of Object.values(byCategory)) c.accuracy = Number((c.passed / c.total).toFixed(3));
const total = results.length, passed = results.filter(r => r.passed).length;
const memory = await page.evaluate(() => performance.memory ? {usedJSHeapMB: Math.round(performance.memory.usedJSHeapSize / 1048576)} : null).catch(() => null);
const fileSha = sha256 || crypto.createHash('sha256').update(await fsp.readFile(ggufPath)).digest('hex');
const summary = {
  model: modelName, revision, sha256: fileSha, sizeBytes: (await fsp.stat(ggufPath)).size,
  startedAt: started, finishedAt: new Date().toISOString(),
  offlineAfterFirstCase: offline, chromium: 'playwright persistent profile',
  total, passed, accuracy: Number((passed / total).toFixed(3)),
  byCategory, memory, results,
};
await fsp.writeFile(outPath, JSON.stringify(summary, null, 2));
console.log('SUMMARY', JSON.stringify({model: modelName, total, passed, accuracy: summary.accuracy, byCategory}));
await context.close();
server.close();
