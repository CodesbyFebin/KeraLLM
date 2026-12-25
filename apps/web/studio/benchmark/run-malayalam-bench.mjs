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
//     --out results.json [--cases file.jsonl] [--limit N] [--profile dir] [--port 4193]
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
import {score} from './score.mjs';
import {route, conversionInput} from '../router.mjs';
import {transliterate} from '../transliterate.mjs';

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

const hasher=crypto.createHash('sha256');
for await(const chunk of fs.createReadStream(ggufPath))hasher.update(chunk);
const fileSha=hasher.digest('hex');
if(sha256&&sha256!==fileSha)throw Error('Benchmark model digest mismatch');
const fileSize = (await fsp.stat(ggufPath)).size;

const types = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.zip': 'application/zip', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.svg': 'image/svg+xml'};
// Map URL paths to files once at startup; request input is only a lookup key and
// never becomes part of a filesystem path.
async function listFiles(dir, prefix = '') {
  const map = new Map();
  for (const entry of await fsp.readdir(dir, {withFileTypes: true})) {
    const url = prefix + '/' + entry.name;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) for (const [k, v] of await listFiles(full, url)) map.set(k, v);
    else map.set(url, full);
  }
  return map;
}
const files = await listFiles(publicRoot);
const server = http.createServer((req, res) => {
  let url;
  try { url = decodeURIComponent(req.url.split('?')[0]); } catch { res.writeHead(400); res.end('bad request'); return; }
  const file = files.get(url);
  if (!file) { res.writeHead(404); res.end('not found'); return; }
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); res.end('not found'); return; }
    res.writeHead(200, {'content-type': types[path.extname(file)] || 'application/octet-stream'});
    res.end(data);
  });
});
await new Promise(resolve => server.listen(port, '127.0.0.1', resolve));

const casesFile = arg('cases', path.join(here, 'malayalam-200.jsonl'));
const cases = (await fsp.readFile(casesFile, 'utf8'))
  .split('\n').filter(Boolean).map(line => JSON.parse(line));
const selected = limit > 0 ? cases.slice(0, limit) : cases;

const mlCount = text => (text.match(/[\u0D00-\u0D7F]/g) || []).length;

const context = await chromium.launchPersistentContext(profile, {
  executablePath: process.env.CHROMIUM_PATH || undefined,
  headless: true,
  args: ['--no-sandbox'],
  ...(process.env.KERALLM_BROWSER_PROXY?{proxy:{server:process.env.KERALLM_BROWSER_PROXY,bypass:'localhost,127.0.0.1'}}:{}),
  ...(process.env.KERALLM_BROWSER_HOME?{env:{...process.env,HOME:process.env.KERALLM_BROWSER_HOME}}:{})
});
const page = await context.newPage();
page.setDefaultTimeout(30000);
await page.goto(`http://127.0.0.1:${port}/studio/index.html`);
await page.locator('#settings').click();
await page.locator('#downloads').check();
await page.locator('#gguf').setInputFiles(ggufPath);
await page.locator('#close').click();
const nativeRouted=args.includes('--native-route');
await page.locator('#provider').selectOption(nativeRouted?'auto':'wllama');
if(nativeRouted){
  // Warm the real translation path on an unrelated sentence before the scored
  // cases; do not use or inspect reference answers for routing or preparation.
  await page.locator('#prompt').fill('Translate to Malayalam: A bird flies.');
  await page.locator('#send').click();
  await page.waitForFunction(()=>document.querySelector('#notice').textContent.startsWith('Completed · keratranslate')||(!document.querySelector('#send').disabled&&!document.querySelector('#notice').textContent.startsWith('Preparing')),null,{timeout:300000});
  await page.waitForFunction(()=>!document.querySelector('#send').disabled,null,{timeout:300000});
  if(!(await page.locator('#notice').textContent()).startsWith('Completed · keratranslate'))
    console.warn('Translation preparation failed:',await page.locator('#notice').textContent());
}

const results = [];
let offline = false;
const started = new Date().toISOString();
function buildSummary() {
  const byCategory = {};
  for (const r of results) {
    const c = (byCategory[r.category] ||= {total: 0, passed: 0});
    c.total += 1; if (r.passed) c.passed += 1;
  }
  for (const c of Object.values(byCategory)) c.accuracy = Number((c.passed / c.total).toFixed(3));
  const passed = results.filter(r => r.passed).length;
  return {
    model: modelName, revision, sha256: fileSha, sizeBytes: fileSize,
    startedAt: started, updatedAt: new Date().toISOString(),
    offlineAfterFirstCase: offline, routed: routed||nativeRouted, nativeRouted, scorer:'v1', chromium: 'playwright persistent profile',
    total: results.length, passed, accuracy: results.length ? Number((passed / results.length).toFixed(3)) : 0,
    byCategory, results,
  };
}
const routed = args.includes('--route');
for (const [index, item] of selected.entries()) {
  if (index === 1 && !offline) { await context.setOffline(true); offline = true; }
  const decision = routed&&!nativeRouted ? route(item.prompt) : {engine: 'model'};
  if (decision.engine === 'keramanglish') {
    const output = transliterate(conversionInput(item.prompt));
    const passed = score(output, item.check);
    results.push({id: item.id, category: item.category, prompt: item.prompt, response: output, source: 'keramanglish', passed, ms: 0, tokens: 0, tps: 0, offline});
    await fsp.writeFile(outPath, JSON.stringify(buildSummary(), null, 2));
    console.log(`CASE ${index + 1}/${selected.length} ${item.id} ${passed ? 'PASS' : 'FAIL'} keramanglish`);
    continue;
  }
  const t0 = Date.now();
  let notice = '', response = '', error = '';
  try {
    await page.locator('#new').click();
    await page.locator('#prompt').fill(item.prompt);
    await page.locator('#send').click();
    await page.waitForFunction(() => {
      const t = document.querySelector('#notice')?.textContent || '';
      return !document.querySelector('#send').disabled && !/^Preparing /.test(t);
    }, null, {timeout: 180000});
    notice = (await page.locator('#notice').textContent()) || '';
    if(!notice.startsWith('Completed ·'))throw Error(notice||'Generation ended without completion');
    response = ((await page.locator('.assistant').last().textContent()) || '').trim();
    await page.waitForFunction(() => document.querySelector('#send') && !document.querySelector('#send').disabled, null, {timeout: 30000}).catch(() => {});
  } catch (e) { error = String(e.message || e).slice(0, 200);
    if(await page.locator('#stop').isEnabled().catch(()=>false)){
      await page.locator('#stop').click().catch(()=>{});
      await page.waitForFunction(()=>!document.querySelector('#send').disabled,null,{timeout:30000}).catch(()=>{});
    }
  }
  const ms = Date.now() - t0;
  const tokens = Number((notice.match(/(\d+) tokens/) || [])[1] || 0);
  const tps = Number((notice.match(/([\d.]+) tok\/s/) || [])[1] || 0);
  const passed = !error && score(response, item.check);
  results.push({id: item.id, category: item.category, prompt: item.prompt, response, source: notice.match(/^Completed · ([^·]+)/)?.[1]?.trim()||'model', passed, ms, tokens, tps, offline, error: error || undefined});
  // Persist after every case so a long run is never lost.
  await fsp.writeFile(outPath, JSON.stringify(buildSummary(), null, 2));
  console.log(`CASE ${index + 1}/${selected.length} ${item.id} ${passed ? 'PASS' : 'FAIL'} ${ms}ms ${tokens}tok ${tps}tok/s`);
}

const summary = buildSummary();
summary.memory = await page.evaluate(() => performance.memory ? {usedJSHeapMB: Math.round(performance.memory.usedJSHeapSize / 1048576)} : null).catch(() => null);
summary.finishedAt = new Date().toISOString();
await fsp.writeFile(outPath, JSON.stringify(summary, null, 2));
console.log('SUMMARY', JSON.stringify({model: modelName, total: summary.total, passed: summary.passed, accuracy: summary.accuracy, byCategory: summary.byCategory}));
await context.close();
server.close();
