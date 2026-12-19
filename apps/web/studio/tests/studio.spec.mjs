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
test('live Transformers CPU generation (requires model-host access)',async({page,context})=>{
 test.skip(process.env.KERALLM_LIVE_BROWSER!=='1','Enable real model download with KERALLM_LIVE_BROWSER=1');
 await page.goto('/studio/index.html');await page.locator('#settings').click();await page.locator('#downloads').check();await page.locator('#close').click();
 await page.locator('#prompt').fill('Give one word for a color.');await expect(page.locator('#prompt')).toHaveValue('Give one word for a color.');await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('tok/s',{timeout:165000});await expect(page.locator('.assistant')).not.toBeEmpty();
 await page.evaluate(()=>navigator.serviceWorker.ready);await context.setOffline(true);await page.reload();await page.locator('#history button').click();await expect(page.locator('.assistant')).not.toBeEmpty();
 await page.locator('#prompt').fill('Say one word for a fruit.');await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('tok/s',{timeout:165000});await expect(page.locator('.assistant').last()).not.toBeEmpty();
});
function pdfFixture(text=''){const stream=text?`BT /F1 18 Tf 40 700 Td (${text}) Tj ET`:'';const objects=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>','<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',`<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`];let out='%PDF-1.4\n';const offsets=[];for(const [i,obj] of objects.entries()){offsets.push(out.length);out+=`${i+1} 0 obj\n${obj}\nendobj\n`;}const xref=out.length;out+='xref\n0 6\n0000000000 65535 f \n'+offsets.map(n=>String(n).padStart(10,'0')+' 00000 n \n').join('')+`trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;return Buffer.from(out);}
test('real PDF.js parses an empty document and refuses an empty index',async({page})=>{
 await page.goto('/studio/index.html');await page.locator('#settings').click();await page.locator('#downloads').check();await page.locator('#close').click();await page.locator('#document').setInputFiles({name:'empty.pdf',mimeType:'application/pdf',buffer:pdfFixture()});await expect(page.locator('#notice')).toContainText('No extractable text');
});
test('live multilingual PDF embeddings are stored locally',async({page})=>{
 test.skip(process.env.KERALLM_LIVE_BROWSER!=='1','Requires real multilingual model download');await page.goto('/studio/index.html');await page.locator('#settings').click();await page.locator('#downloads').check();await page.locator('#close').click();await page.locator('#document').setInputFiles({name:'kerala.pdf',mimeType:'application/pdf',buffer:pdfFixture('Kerala capital is Thiruvananthapuram.')});await expect(page.locator('#notice')).toContainText('Indexed 1 excerpts locally',{timeout:165000});
 const docs=await page.evaluate(()=>new Promise((resolve,reject)=>{const r=indexedDB.open('kerallm-studio');r.onsuccess=()=>{const db=r.result;const q=db.transaction('docs').objectStore('docs').getAll();q.onsuccess=()=>{db.close();resolve(q.result);};q.onerror=()=>reject(q.error);};r.onerror=()=>reject(r.error);}));
 expect(docs[0].entries[0].text).toContain('Thiruvananthapuram');expect(docs[0].entries[0].page).toBe(1);expect(docs[0].entries[0].vector.length).toBeGreaterThan(100);
});
test('live WebLLM real Malayalam prompt (requires WebGPU and model host)',async({page})=>{
 test.skip(process.env.KERALLM_LIVE_WEBGPU!=='1','Set KERALLM_LIVE_WEBGPU=1 on a WebGPU-capable browser');
 await page.goto('/studio/index.html');
 test.skip(!(await page.evaluate(async()=>!!(await navigator.gpu?.requestAdapter()))),'No WebGPU adapter');
 await page.locator('#settings').click();await page.locator('#downloads').check();await page.locator('#close').click();
 await page.locator('#provider').selectOption('webllm');
 await page.locator('#prompt').fill('മലയാളത്തിൽ ഒരു ചെറിയ അഭിവാദ്യം എഴുതുക.');
 await page.locator('#send').click();
 await expect(page.locator('#notice')).toContainText('Completed · webllm',{timeout:165000});
 await expect(page.locator('.assistant')).not.toBeEmpty();
 // Require Malayalam output, not a timing-based claim.
 expect(await page.locator('.assistant').textContent()).toMatch(/[\u0D00-\u0D7F]/u);
});
test('live wllama GGUF generates real text in offline browser after import',async({page,context})=>{
 test.skip(!process.env.KERALLM_GGUF_PATH,'Supply an actual compatible GGUF artifact via KERALLM_GGUF_PATH');
 await page.goto('/studio/index.html');await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.locator('#settings').click();await page.locator('#gguf').setInputFiles(process.env.KERALLM_GGUF_PATH);
 await page.locator('#close').click();await page.locator('#provider').selectOption('wllama');
 await context.setOffline(true);
 await page.locator('#prompt').fill('Say hello in one sentence.');await page.locator('#send').click();
 await expect(page.locator('#notice')).toContainText('Completed · wllama',{timeout:165000});
 await expect(page.locator('.assistant')).not.toBeEmpty();
});
test('live pinned GGUF browser download persists and generates after offline reload',async({page,context})=>{
 test.skip(process.env.KERALLM_LIVE_GGUF_DOWNLOAD!=='1','Enable real 105 MB browser model download');
 test.setTimeout(300000);
 await page.goto('/studio/index.html');await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.locator('#settings').click();await page.locator('#downloads').check();
 await page.locator('#downloadGGUF').click();
 await expect(page.locator('#prepareStatus')).toContainText('full SHA-256 verified and stored locally',{timeout:220000});
 await context.setOffline(true);await page.reload();
 await page.locator('#provider').selectOption('hybrid');await page.locator('#prompt').fill('Say hello in one short sentence.');
 await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('Completed · wllama',{timeout:150000});
 await expect(page.locator('.assistant')).not.toBeEmpty();
});
