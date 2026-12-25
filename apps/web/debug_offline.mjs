import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {chromium} from '@playwright/test';
const root = '/scratch/work/KeraLLM/apps/web/public';
const types = {'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.css':'text/css','.zip':'application/zip','.mp3':'audio/mpeg','.woff2':'font/woff2','.svg':'image/svg+xml'};
const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  fs.readFile(p, (err, data) => { if (err) { res.writeHead(404); res.end('nf'); return; } res.writeHead(200, {'content-type': types[path.extname(p)] || 'application/octet-stream'}); res.end(data); });
});
await new Promise(r => server.listen(4199, '127.0.0.1', r));
const browser = await chromium.launch({executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox']});
const context = await browser.newContext();
const page = await context.newPage();
page.on('console', m => { const t = m.text(); if (!t.includes('Download the React DevTools')) console.log('CONSOLE', m.type(), t.slice(0, 300)); });
await page.goto('http://127.0.0.1:4199/studio/index.html');
await page.locator('#settings').click(); await page.locator('#downloads').check(); await page.locator('#close').click();
await page.locator('#prompt').fill('Give one word for a color.');
await page.locator('#send').click();
await page.waitForFunction(() => /tok\/s/.test(document.querySelector('#notice')?.textContent || ''), null, {timeout: 170000});
console.log('ONLINE NOTICE:', await page.locator('#notice').textContent());
const cachesDump = await page.evaluate(async () => {
  const names = await caches.keys(); const out = {};
  for (const n of names) { const c = await caches.open(n); const reqs = await c.keys(); out[n] = {count: reqs.length, sample: reqs.slice(0, 5).map(r => r.url)}; }
  return out;
});
console.log('CACHES:', JSON.stringify(cachesDump).slice(0, 1200));
await page.evaluate(() => navigator.serviceWorker.ready);
await context.setOffline(true);
const failed = [];
page.on('requestfailed', r => failed.push(r.url().slice(0, 200) + ' :: ' + (r.failure()?.errorText || '')));
await page.reload();
await page.locator('#history button').click();
await page.locator('#prompt').fill('Say one word for a fruit.');
await page.locator('#send').click();
await page.waitForFunction(() => { const t = document.querySelector('#notice')?.textContent || ''; return /tok\/s|Failed|failed|error/i.test(t); }, null, {timeout: 120000}).catch(() => {});
console.log('OFFLINE NOTICE:', await page.locator('#notice').textContent());
console.log('FAILED REQUESTS:', JSON.stringify(failed.slice(0, 15), null, 1));
await browser.close(); server.close();
