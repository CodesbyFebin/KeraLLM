import {test,expect,chromium} from '@playwright/test';
import {mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';

test('real Malayalam translation and multilingual document index survive an offline browser restart',async()=>{
 test.skip(process.env.KERALLM_LIVE_BROWSER!=='1','Requires real upstream ONNX downloads');
 test.setTimeout(600000);
 const dir=await mkdtemp(path.join(tmpdir(),'kerallm-native-'));
 const opts={headless:true,baseURL:'http://127.0.0.1:4175',executablePath:process.env.CHROMIUM_PATH||undefined,
  args:['--no-sandbox'],...(process.env.KERALLM_BROWSER_PROXY?{proxy:{server:process.env.KERALLM_BROWSER_PROXY,bypass:'localhost,127.0.0.1'}}:{}),
  ...(process.env.KERALLM_BROWSER_HOME?{env:{...process.env,HOME:process.env.KERALLM_BROWSER_HOME}}:{})};
 let context;
 const setup=async()=>{
  context=await chromium.launchPersistentContext(dir,opts);
  const page=await context.newPage();
  page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log('BROWSER',m.text());});
  page.on('pageerror',e=>console.log('PAGE',e.message));
  await page.goto('/studio/index.html');
  await expect(page.locator('#send')).toBeEnabled();
  return page;
 };
 const send=async(page,prompt,engine)=>{
  await page.locator('#new').click();
  await page.locator('#provider').selectOption('auto');
  await page.locator('#prompt').fill(prompt);
  await page.locator('#send').click();
  await expect(page.locator('#notice')).toContainText('Completed · '+engine,{timeout:240000});
  await expect(page.locator('#send')).toBeEnabled({timeout:240000});
  console.log('NOTICE',await page.locator('#notice').textContent());
  await expect(page.locator('#notice')).toContainText('Completed · '+engine);
  return page.locator('.assistant').last().textContent();
 };
 try{
  let page=await setup();
  await page.locator('#settings').click();
  await page.locator('#downloads').check();
  await page.locator('#close').click();
  const first=await send(page,'Translate to Malayalam: The cat is sleeping.','keratranslate');
  console.log('TRANSLATION',first);
  expect(first).toMatch(/[\u0D00-\u0D7F]{3,}/);
  await page.locator('#document').setInputFiles({name:'multilingual.txt',mimeType:'text/plain',buffer:Buffer.from('The research station measures rainfall in the mountains.\n\nവിദ്യാർത്ഥികൾ ശാസ്ത്ര പരീക്ഷണം നടത്തുന്നു.')});
  await expect(page.locator('#notice')).toContainText('Indexed ',{timeout:240000});
  await expect(page.locator('#send')).toBeEnabled();
  const docs=await page.evaluate(async()=>new Promise((resolve,reject)=>{
   const req=indexedDB.open('kerallm-studio',3);req.onerror=()=>reject(req.error);
   req.onsuccess=()=>{const db=req.result;const r=db.transaction('docs').objectStore('docs').getAll();r.onsuccess=()=>{db.close();resolve(r.result);};r.onerror=()=>reject(r.error);};
  }));
  expect(docs[0].entries[0].vector).toHaveLength(384);
  expect(docs[0].embeddingVersion).toContain('761b726');
  await page.evaluate(()=>navigator.serviceWorker.ready);
  await context.close();context=null;
  context=await chromium.launchPersistentContext(dir,{...opts,offline:true});
  page=await context.newPage();
  await page.goto('/studio/index.html');
  await expect(page.locator('#status')).toContainText('Offline');
  const second=await send(page,'Translate to Malayalam: The cat is sleeping.','keratranslate');
  console.log('OFFLINE TRANSLATION',second);
  expect(second).toBe(first);
  await page.locator('#document').setInputFiles({name:'offline.txt',mimeType:'text/plain',buffer:Buffer.from('മഴ പെയ്യുമ്പോൾ മണ്ണിൽ വെള്ളം നിറയുന്നു.')});
  await expect(page.locator('#notice')).toContainText('Indexed ',{timeout:120000});
  const retrieved=await send(page,'KeraRAG: Where does the research station measure rainfall?','kerarag');
  console.log('OFFLINE RAG',retrieved);
  expect(retrieved).toContain('research station measures rainfall');
  await expect(page.getByText('Retrieved sources: multilingual.txt · p. 1')).toBeVisible();
  // Actual offline embedding retrieval against the independently sourced corpus.
  const answer=await send(page,'KeraKnowledge: What is the capital of Kerala?','keraknowledge');
  console.log('KNOWLEDGE',answer);
  expect(answer).toContain('Thiruvananthapuram');
  await expect(page.getByRole('link',{name:/Wikidata Kerala/})).toHaveAttribute('href',/oldid=/);
 }finally{await context?.close();await rm(dir,{recursive:true,force:true});}
});
