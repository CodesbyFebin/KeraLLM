import {test,expect} from '@playwright/test';
test('repository audit is searchable offline and distinguishes real integrations from unresolved references',async({page,context})=>{
 await page.goto('/studio/index.html#models');
 await expect(page.locator('#upstreamSummary')).toContainText('146 submitted names audited');
 await page.locator('#upstreamFilter').selectOption('new-integration');
 await expect(page.locator('#upstreamCount')).toContainText('5 matching repositories');
 await page.locator('#upstreamQuery').fill('polars');
 await expect(page.locator('#upstreamList')).toContainText('pola-rs/polars');
 await expect(page.locator('#upstreamList')).toContainText('polars==1.38.1');
 await page.evaluate(()=>navigator.serviceWorker.ready);
 await context.setOffline(true);await page.reload();
 await page.locator('#upstreamFilter').selectOption('unresolved');
 await expect(page.locator('#upstreamCount')).toContainText('11 matching repositories');
 await expect(page.locator('#upstreamList')).toContainText('no verified candidate');
 await page.evaluate(()=>location.hash='train');
 await expect(page.locator('#profileEvidence')).toContainText('321 documents');
 await expect(page.locator('#indicShiftRows')).toContainText('Indic Shift 262k');
 await expect(page.locator('#indicShiftRows')).toContainText('1.883779');
});
test('upstream catalog and local SQL controls fit mobile viewport',async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await page.goto('/studio/index.html#models');
 await expect(page.locator('#upstreamSummary')).toContainText('146');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.evaluate(()=>location.hash='lab');
 await expect(page.locator('#sqlRun')).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
