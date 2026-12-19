import {test,expect} from '@playwright/test';
test('KeraCore import is explicit and missing checkpoint cannot generate',async({page})=>{
 await page.goto('/studio/index.html#models');await expect(page.locator('#settings')).toBeEnabled();
 await expect(page.locator('#coreStatus')).toHaveText('No saved KeraCore checkpoint.');
 await expect(page.locator('#coreGenerate')).toBeDisabled();
 await page.locator('#coreArchive').setInputFiles({name:'wrong.zip',mimeType:'application/zip',buffer:Buffer.from('wrong')});
 page.once('dialog',d=>d.accept());await page.locator('#coreImport').click();await expect(page.locator('#coreStatus')).toContainText('Select the exact 50 MB');
 await expect(page.locator('#coreGenerate')).toBeDisabled();
});
test('real uploaded KeraCore checkpoint persists and runs WASM offline after reload',async({page,context})=>{
 test.skip(!process.env.KERALLM_CORE_ZIP,'Supply real uploaded 50 MB archive (not in Git)');
 await page.goto('/studio/index.html#models');await expect(page.locator('#settings')).toBeEnabled();
 await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.locator('#coreArchive').setInputFiles(process.env.KERALLM_CORE_ZIP);
 page.once('dialog',d=>d.accept());await page.locator('#coreImport').click();
 await expect(page.locator('#coreStatus')).toContainText('Checkpoint tensors validated and cached',{timeout:60000});
 await context.setOffline(true);await page.reload();
 await expect(page.locator('#coreStatus')).toContainText('Verified archive previously imported');
 await page.locator('#coreWords').fill('12');await page.locator('#coreGenerate').click();
 await expect(page.locator('#coreStatus')).toContainText('Completed · WebAssembly',{timeout:60000});
 await expect(page.locator('#coreOutput')).toContainText(/[\u0D00-\u0D7F]/u);
 page.once('dialog',d=>d.accept());await page.locator('#coreDelete').click();
 await expect(page.locator('#coreStatus')).toHaveText('Checkpoint removed.');await expect(page.locator('#coreGenerate')).toBeDisabled();
});
test('uploaded lexicon search and self-reported familiar cards persist offline',async({page,context})=>{
 await page.goto('/studio/index.html#learn');await expect(page.locator('#settings')).toBeEnabled();await page.evaluate(()=>navigator.serviceWorker.ready);
 await expect(page.locator('#lexProgress')).toContainText('0 / 110');
 await page.locator('#lexSearch').fill('vellam');await expect(page.locator('#lexWord')).toHaveText('വെള്ളം');
 await page.locator('#lexReveal').click();await expect(page.locator('#lexMeaning')).toContainText('water');
 await page.locator('#lexDone').click();await expect(page.locator('#lexProgress')).toContainText('1 / 110');
 await context.setOffline(true);await page.reload();await expect(page.locator('#lexProgress')).toContainText('1 / 110');
 await page.locator('#lexSearch').fill('vellam');await expect(page.locator('#lexDone')).toHaveText('Mark for practice');
});
