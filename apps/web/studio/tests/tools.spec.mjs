import {test,expect} from '@playwright/test';
test('real local language tools run offline and preserve Malayalam',async({page,context})=>{
 await page.goto('/studio/index.html#tools');await expect(page.getByRole('heading',{name:/KeraTools/})).toBeVisible();await page.evaluate(()=>navigator.serviceWorker.ready);
 await context.setOffline(true);await page.reload();
 await page.locator('#normInput').fill('അവന്‍ വന്നു ൨');await page.locator('#normDigits').check();await page.locator('#normRun').click();await expect(page.locator('#normOutput')).toHaveText('അവൻ വന്നു 2');
 await page.locator('#numberInput').fill('₹൨.൫ ലക്ഷം');await page.locator('#parseNumber').click();await expect(page.locator('#numberOutput')).toContainText('25000000');
 await page.locator('#dateInput').fill('൨൯ ഫെബ്രുവരി ൨൦൨൪');await page.locator('#parseDate').click();await expect(page.locator('#dateOutput')).toContainText('2024-02-29');
 await expect(page.locator('#draftType option')).toHaveCount(60);await page.locator('#draftRecipient').fill('പ്രധാനാധ്യാപകൻ');await page.locator('#draftDetails').fill('അവധി വേണം');await page.locator('#draftSender').fill('വിദ്യാർത്ഥി');await page.getByRole('button',{name:'Create draft offline'}).click();await expect(page.locator('#draftOutput')).toContainText('അവധി വേണം');
 const draft=page.waitForEvent('download');await page.locator('#draftDownload').click();expect((await draft).suggestedFilename()).toBe('kerallm-draft.txt');
 await page.locator('#dictionaryQuery').fill('water');await expect(page.locator('#dictionaryResults')).toContainText('വെള്ളം');await page.locator('#dictionaryQuery').fill('zzzz');await expect(page.locator('#dictionaryResults')).toContainText('No matching word');
 await page.locator('#circularText').fill('ഇത് അറിയിപ്പാണ്. അവസാന തീയതി 20 December.');await page.locator('#circularQuery').fill('December');await page.locator('#searchCircular').click();await expect(page.locator('#circularResults')).toContainText('Sentence 2: അവസാന തീയതി 20 December.');
 await expect(page.locator('#shapingGrid span')).toHaveCount(200);
 await page.locator('#registerInput').fill('മലയാളം');await page.locator('#teachPrompt').click();await expect(page.locator('#prompt')).toHaveValue(/rule first, example second/);
 await page.locator('#prompt').fill('namaskaram project');await page.locator('#transliterate').click();await expect(page.locator('#prompt')).toHaveValue('നമസ്കാരം project');await page.locator('#undoTransliterate').click();await expect(page.locator('#prompt')).toHaveValue('namaskaram project');
});
test('real missing-file failure records only a local code, export and delete work; compact mode blocks cloud',async({page,context})=>{
 await page.goto('/studio/index.html');await page.evaluate(()=>navigator.serviceWorker.ready);await context.setOffline(true);
 await page.locator('#provider').selectOption('wllama');await page.locator('#prompt').fill('private prompt must not be logged');await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('Select a GGUF file');
 await page.getByRole('button',{name:'KeraTools',exact:true}).click();await expect(page.locator('#localErrors')).toContainText('generation-failed');await expect(page.locator('#usageMeter')).toContainText('token count unavailable');
 await page.reload();await expect(page.locator('#localErrors')).toContainText('generation-failed');
 const event=page.waitForEvent('download');await page.locator('#exportDiagnostics').click();const log=await event;const stream=await log.createReadStream();let text='';for await(const chunk of stream)text+=chunk.toString();const records=JSON.parse(text);expect(records.some(r=>r.code==='generation-failed')).toBeTruthy();expect(text).not.toContain('private prompt');for(const r of records)expect(Object.keys(r)).toEqual(['code','at']);
 await page.locator('#clearDiagnostics').click();await expect(page.locator('#localErrors')).toHaveText('No local diagnostics.');
 await page.locator('#probeDevice').click();await expect(page.locator('#deviceResult')).toContainText('Recommendation:');await page.locator('#applyRecommendation').click();await expect(page.locator('#deviceResult')).toContainText('no model download started');
 await page.getByRole('button',{name:'KeraChat',exact:true}).click();await page.locator('#provider').selectOption('cloud');await page.locator('#compactAnswer').check();await page.locator('#prompt').fill('test');await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('Compact mode is local only');
});
test('worksheet key exists separately and real tokenizer measurements are tabulated',async({page})=>{
 await page.goto('/studio/index.html#learn');await expect(page.locator('#printKey')).toBeHidden();await page.emulateMedia({media:'print'});await page.evaluate(()=>document.body.classList.add('print-lesson'));await expect(page.locator('#printKey')).toBeVisible();await expect(page.locator('#printKey')).toContainText('നമസ്കാരം — Hello');expect(await page.locator('#printKey').evaluate(e=>getComputedStyle(e).breakBefore)).toBe('page');await page.emulateMedia({media:'screen'});await page.evaluate(()=>document.body.classList.remove('print-lesson'));await page.getByRole('button',{name:'KeraTrain',exact:true}).click();await expect(page.locator('#fertilityRows tr')).toHaveCount(7);
});
test('PNG renderer exports stored authored conversation text at three viewport widths',async({page})=>{
 // Authored rendering fixture; this does not exercise or claim inference.
 await page.goto('/studio/index.html');
 await page.evaluate(()=>new Promise((resolve,reject)=>{const r=indexedDB.open('kerallm-studio');r.onsuccess=()=>{const db=r.result,tx=db.transaction('chats','readwrite');tx.objectStore('chats').put({id:'render-fixture',updated:Date.now(),messages:[{role:'user',content:'കൂട്ടക്ഷരങ്ങൾ?'},{role:'assistant',content:'മലയാളം — അക്ഷരങ്ങൾ.'}]});tx.oncomplete=()=>{db.close();resolve();};tx.onerror=()=>reject(tx.error);};r.onerror=()=>reject(r.error);}));
 await page.reload();await page.locator('#history button').first().click();await page.getByRole('button',{name:'KeraTools',exact:true}).click();
 for(const width of [390,768,1280]){await page.setViewportSize({width,height:840});const event=page.waitForEvent('download');await page.locator('#shareChatImage').click();const result=await event;const stream=await result.createReadStream();const buffers=[];for await(const chunk of stream)buffers.push(chunk);const png=Buffer.concat(buffers);expect(png.subarray(0,8).toString('hex')).toBe('89504e470d0a1a0a');expect(png.readUInt32BE(16)).toBe(1080);expect(png.length).toBeGreaterThan(3000);}
});
