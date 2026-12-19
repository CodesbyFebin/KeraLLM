import {test,expect} from '@playwright/test';
test('Malayalam shell, consent, credentials, theme, mobile and offline',async({page,context})=>{
 await page.goto('/studio/index.html');await expect(page.getByRole('heading',{name:'നമസ്കാരം!'})).toBeVisible();
 await page.locator('#prompt').fill('മലയാളം');await page.locator('#send').click();await expect(page.locator('#panel')).toBeVisible();await expect(page.locator('#notice')).toContainText('Enable model downloads');
 await page.locator('#token').fill('never-persist-this');await page.locator('#close').click();
 await page.locator('#provider').selectOption('cloud');await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('explicit consent');
 await page.locator('#close').click();await page.locator('#theme').click();await expect(page.locator('body')).toHaveClass('dark');
 await page.evaluate(()=>navigator.serviceWorker.ready);await page.reload();await expect(page.locator('body')).toHaveClass('dark');await page.locator('#settings').click();await expect(page.locator('#token')).toHaveValue('');await page.locator('#close').click();
 await page.setViewportSize({width:390,height:844});await page.locator('#drawer').click();await expect(page.locator('#sidebar')).toHaveClass('open');await page.locator('#closeDrawer').click();
 await context.setOffline(true);await page.reload();await expect(page.locator('#status')).toContainText('Offline');await expect(page.locator('#prompt')).toBeVisible();
});
test('real IndexedDB migration, export and safe display',async({page})=>{
 await page.goto('/studio/icon.svg');await page.evaluate(()=>new Promise((res,rej)=>{const r=indexedDB.open('kerallm-studio',1);r.onupgradeneeded=()=>r.result.createObjectStore('chats',{keyPath:'id'});r.onsuccess=()=>{const db=r.result;const tx=db.transaction('chats','readwrite');tx.objectStore('chats').put({id:'v1',updated:1,messages:[{role:'user',content:'<img src=x onerror=alert(1)> മലയാളം'}]});tx.oncomplete=()=>{db.close();res();};};r.onerror=()=>rej(r.error);}));
 await page.goto('/studio/index.html');await page.locator('#history button').click();await expect(page.locator('.message.user')).toContainText('<img src=x onerror=alert(1)>');await expect(page.locator('.message img')).toHaveCount(0);
 await page.locator('#settings').click();const download=page.waitForEvent('download');await page.locator('#export').click();expect((await download).suggestedFilename()).toBe('kerallm-local.json');page.on('dialog',d=>d.accept());await page.locator('#clear').click();await expect(page.locator('#history button')).toHaveCount(0);
});
test('live Transformers CPU generation (requires model-host access)',async({page})=>{
 test.skip(process.env.KERALLM_LIVE_BROWSER!=='1','Enable real model download with KERALLM_LIVE_BROWSER=1');
 await page.goto('/studio/index.html');await page.locator('#settings').click();await page.locator('#downloads').check();await page.locator('#close').click();
 await page.locator('#prompt').fill('Give one word for a color.');await expect(page.locator('#prompt')).toHaveValue('Give one word for a color.');await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('tok/s',{timeout:165000});await expect(page.locator('.assistant')).not.toBeEmpty();
 await page.reload();await page.locator('#history button').click();await expect(page.locator('.assistant')).not.toBeEmpty();
});
