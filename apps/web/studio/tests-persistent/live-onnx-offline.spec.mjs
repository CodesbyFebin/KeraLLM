import {test as base, expect, chromium} from '@playwright/test';
import {mkdtemp, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';

const test = base.extend({
  context: async ({}, use) => {
    const dir = await mkdtemp(path.join(tmpdir(), 'kerallm-persistent-'));
    const context = await chromium.launchPersistentContext(dir, {
      headless: true,
      baseURL: 'http://127.0.0.1:4175',
      executablePath: process.env.CHROMIUM_PATH || undefined,
      args: ['--no-sandbox'],
    });
    await use(context);
    await context.close();
    await rm(dir, {recursive: true, force: true});
  },
});

test('live ONNX model persists in the browser cache and generates after an offline reload', async ({context}) => {
  test.skip(process.env.KERALLM_LIVE_BROWSER !== '1', 'Set KERALLM_LIVE_BROWSER=1 to download the real ONNX model');
  test.setTimeout(300000);
  const page = await context.newPage();
  await page.goto('/studio/index.html');
  await page.locator('#settings').click();
  await page.locator('#downloads').check();
  await page.locator('#close').click();
  await page.locator('#prompt').fill('Give one word for a color.');
  await page.locator('#send').click();
  await expect(page.locator('#notice')).toContainText('tok/s', {timeout: 170000});
  await expect(page.locator('.assistant').last()).not.toBeEmpty();
  const cached = await page.evaluate(async () => {
    const c = await caches.open('transformers-cache');
    return (await c.keys()).some(r => r.url.includes('model_q4.onnx'));
  });
  expect(cached).toBe(true);
  await page.evaluate(() => navigator.serviceWorker.ready);
  await context.setOffline(true);
  await page.reload();
  await page.locator('#history button').click();
  await page.locator('#prompt').fill('Say one word for a fruit.');
  await page.locator('#send').click();
  await expect(page.locator('#notice')).toContainText('tok/s', {timeout: 170000});
  await expect(page.locator('.assistant').last()).not.toBeEmpty();
});
