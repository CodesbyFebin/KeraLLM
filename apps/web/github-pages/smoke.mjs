import {chromium} from '@playwright/test';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {rename} from 'node:fs/promises';
import {resolve} from 'node:path';
const root=fileURLToPath(new URL('../.next/pages-preview/',import.meta.url));
const port=4189,live=process.env.KERALLM_PREVIEW_URL,base=live||'http://127.0.0.1:'+port+'/KeraLLM/';
if(new URL(base).pathname!=='/KeraLLM/'||(live&&new URL(base).protocol!=='https:'))throw Error('Preview URL must be an HTTPS /KeraLLM/ project root');
const server=live?null:spawn('python3',['-m','http.server',String(port),'--bind','127.0.0.1','--directory',root],{stdio:'ignore'});
let browser;
try{
 if(!live)for(let i=0;i<100;i++){
  try{if((await fetch(base)).ok)break;}catch{}
  if(i===99)throw Error('Preview server unavailable');
  await new Promise(r=>setTimeout(r,100));
 }
 browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
 const context=await browser.newContext({viewport:{width:1200,height:800}});
 const page=await context.newPage(),errors=[],consoleErrors=[],outside=[];
 page.on('console',m=>{if(m.type()==='error')consoleErrors.push(m.text());});
 page.setDefaultTimeout(30000);
 page.on('pageerror',e=>errors.push(e.message));
 context.on('request',r=>{if(!r.url().startsWith(base)&&!r.url().startsWith('blob:')&&!r.url().startsWith('data:'))outside.push(r.url());});
 await page.goto(base);
 assert.equal(await page.evaluate(()=>document.querySelector('meta[http-equiv="Content-Security-Policy"]')!==null),true);
 await page.waitForFunction(()=>document.querySelector('#offline-state').textContent==='App cache installed',null,{timeout:90000});
 console.log('PASS: cache installation');
 const llms=await page.evaluate(async url=>{const r=await fetch(url);if(!r.ok)throw Error('llms.txt unavailable');return r.text();},base+'llms.txt');
 assert.match(llms,/No trained production KeraLLM/);
 await page.waitForFunction(()=>navigator.serviceWorker.controller!==null);
 const manifest=await (await page.request.get(base+'manifest.json')).json();
 assert.equal(manifest.scope,'/KeraLLM/');
 assert.equal(manifest.theme_color,'#04222b');
 async function assertBrand(){
  assert.equal(await page.locator('link[rel="icon"]').getAttribute('href').then(s=>new URL(s,page.url()).href),base+'favicon.svg');
  const icon=await page.evaluate(async url=>{const response=await fetch(url);return {ok:response.ok,body:await response.text()};},base+'favicon.svg');
  assert.ok(icon.ok);
  const embedded=icon.body.match(/data:image\/webp;base64,([A-Za-z0-9+/=]+)/);
  assert.ok(embedded,'Favicon must embed the supplied artwork, without a network dependency');
  assert.equal(createHash('sha256').update(Buffer.from(embedded[1],'base64')).digest('hex'),'709eb8488244a615d7d488d19445a4da7d910c1ea2fb30df202ff662e330eb25');
  // Decode in the actual browser and inspect the lime mark and teal field.
  const pixels=await page.evaluate(async url=>{const img=new Image();img.src=url;await img.decode();const c=document.createElement('canvas');c.width=c.height=512;const ctx=c.getContext('2d');ctx.drawImage(img,0,0);return [Array.from(ctx.getImageData(150,200,1,1).data),Array.from(ctx.getImageData(60,250,1,1).data)];},base+'favicon.svg');
  assert.ok(pixels[0][1]>200&&pixels[0][3]===255,'Lime K must render');
  assert.ok(pixels[1][0]<30&&pixels[1][1]>60&&pixels[1][2]>70&&pixels[1][3]===255,'Teal field must render');
 }
 await assertBrand();
 for(const icon of manifest.icons){
  const size=Number(icon.sizes.split('x')[0]);
  const dimensions=await page.evaluate(async url=>{const img=new Image();img.src=url;await img.decode();return [img.naturalWidth,img.naturalHeight];},new URL(icon.src,base).href);
  assert.deepEqual(dimensions,[size,size]);
 }
 console.log('PASS: scoped favicon and installed app icon dimensions');
 assert.equal(await page.locator('#cards a').count(),13);
 await page.setViewportSize({width:390,height:844});
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.locator('#cards a').filter({hasText:'KeraDocs'}).click();
 await page.locator('#cards a').first().waitFor();
 assert.equal(await page.locator('#cards a').count(),8);
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.locator('#docs-search').fill('API');
 await page.locator('#cards a').filter({hasText:'Real endpoints, authentication'}).click();
 await page.waitForFunction(()=>document.querySelector('.reference-text')?.textContent.includes('# Gateway API'));
 await page.getByRole('button',{name:'Back to results'}).click();
 await page.locator('[data-category="Tutorials"]').click();
 assert.equal(await page.locator('#cards a').count(),8);
 await page.locator('#cards a').filter({hasText:'Your First KeraLab Notebook'}).click();
 await page.waitForFunction(()=>document.querySelector('#article-body').textContent.includes('Expected total is 42'));
 await page.goto(base);
 console.log('PASS: KeraDocs searchable guides, tutorials, bundled API reference and mobile layout');
 await page.setViewportSize({width:1200,height:800});
 await page.locator('#cards a').filter({hasText:'KeraChat'}).click();
 await page.locator('#settings').waitFor();
 await assertBrand();
 await page.waitForFunction(()=>!document.querySelector('#settings').disabled);
 assert.equal(await page.locator('#provider option[value=cloud]').isDisabled(),true);
 await page.locator('#settings').click();
 assert.equal(await page.locator('#token').isDisabled(),true);
 assert.equal(await page.locator('#cloudConsent').isDisabled(),true);
 assert.equal(await page.locator('#cloudConsent').isChecked(),false);
 await page.locator('#close').click();
 await page.goto(base+'studio/index.html#lab');
 assert.equal(await page.evaluate(()=>crossOriginIsolated),false);
 await page.goto(base+'studio/index.html#voice');
 await page.locator('#voiceSarvamHost #sarvamPanel').waitFor({state:'visible'});
 await page.locator('#sarvamText').fill('നമസ്കാരം');
 await page.locator('#sarvamSpeak').click();
 await page.waitForFunction(()=>document.querySelector('#cw-sarvam-status').textContent.includes('GitHub Pages hosts local tools only.'));
 assert.equal(await page.locator('#sarvamAudio').isHidden(),true);
 assert.equal(await page.locator('#sarvamPending').isHidden(),true);
 await page.goto(base+'studio/index.html#competitions');
 assert.equal(new URL(await page.locator('#competitionLink').getAttribute('href'),page.url()).href,base+'server.html#competitions');
 await page.goto(base+'studio/index.html#lab');
 console.log('PASS: Studio initialized, inline voice gates, competition routing and preview credentials gated');
 await page.locator('#datasetInput').setInputFiles({name:'local.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify([{district:'കൊച്ചി',n:7},{district:'കൊച്ചി',n:35}]))});
 await page.locator('#sqlQuery').fill('SELECT CAST(sum(n) AS INTEGER) AS total FROM dataset');
 await page.locator('#sqlRun').click();
 await page.waitForFunction(()=>document.querySelector('#sqlStatus').textContent.includes('1 result rows'),null,{timeout:90000});
 assert.equal(JSON.parse(await page.locator('#sqlOutput').textContent())[0].total,42);
 console.log('PASS: real DuckDB WASM SQL, subpath, mobile, cloud gates');
 await page.getByRole('textbox',{name:'Python cell 1'}).fill('print(sum(row["n"] for row in dataset))');
 await page.getByRole('textbox',{name:'Python cell 2'}).fill('import sys\nprint(sys.implementation.name)');
 page.on('dialog',d=>d.accept());
 await page.locator('#runNotebook').click();
 await page.waitForFunction(()=>document.querySelector('#labResult').textContent.includes('Completed'),null,{timeout:90000});
 assert.match(await page.locator('#labOutput').textContent(),/42[\s\S]*cpython/);
 console.log('PASS: real Pyodide Python under preview CSP');
 await context.setOffline(true);
 await page.reload();
 await page.locator('#sqlQuery').fill('SELECT CAST(count(*) AS INTEGER) AS n FROM dataset');
 await page.locator('#sqlRun').click();
 await page.waitForFunction(()=>document.querySelector('#sqlStatus').textContent.includes('1 result rows'),null,{timeout:90000});
 assert.equal(JSON.parse(await page.locator('#sqlOutput').textContent())[0].n,2);
 await page.getByRole('textbox',{name:'Python cell 1'}).fill('print(6*7)');
 await page.locator('#runNotebook').click();
 await page.waitForFunction(()=>document.querySelector('#labOutput').textContent.includes('42'),null,{timeout:90000});
 await page.waitForFunction(()=>!document.querySelector('iframe[title="Isolated Python execution"]'),null,{timeout:90000});
 await page.waitForFunction(()=>document.querySelector('#labResult').textContent.includes('Completed'),null,{timeout:90000});
 console.log('PASS: offline isolated CPython after reload');
 await page.goto(base+'studio/learn/index.html');
 await page.getByText('self-test: 13/13 passed').waitFor();
 await assertBrand();
 await page.getByRole('button',{name:/Manglish/}).click();
 await page.locator('textarea').fill('njan innu veetil varam');
 assert.equal(await page.locator('.kr-translit-out').textContent(),'ഞാൻ ഇന്ന് വീട്ടിൽ വരാം');
 await page.goto(base);
 await page.locator('#cards a').filter({hasText:'KeraLearn'}).waitFor();
 await page.goto(base+'studio/tour/index.html');
 await page.getByRole('heading',{name:'Home',exact:true}).waitFor();
 await page.goto(base+'server.html');
 await page.getByRole('heading',{name:'Connected services'}).waitFor();
 assert.deepEqual(outside,[]);
 assert.deepEqual(errors,[]);
 assert.deepEqual(consoleErrors,[]);
 await page.goto(base+'studio/docs/index.html#security-reference');
 await page.waitForFunction(()=>document.querySelector('.reference-text')?.textContent.length>100);
 assert.equal(await page.locator('#article-title').textContent(),'Security & Privacy');
 await page.reload();
 await page.waitForFunction(()=>document.querySelector('.reference-text')?.textContent.length>100);
 assert.equal(await page.locator('#article-title').textContent(),'Security & Privacy');
 assert.deepEqual(outside,[]);assert.deepEqual(errors,[]);assert.deepEqual(consoleErrors,[]);
 console.log('PASS: offline SQL, Malayalam lessons, home, tour, server notice and KeraDocs references; no out-of-scope requests, console errors or page exceptions');
 await context.setOffline(false);
 // A forbidden origin must produce an actual CSP violation rather than a DNS failure.
 async function assertBlocked(url){
  await page.goto(url);
  const blocked=await page.evaluate(async()=>{
   const violation=new Promise(resolve=>{addEventListener('securitypolicyviolation',e=>{if(e.effectiveDirective==='connect-src'&&e.blockedURI.startsWith('https://example.invalid'))resolve(true);},{once:true});});
   await fetch('https://example.invalid/kerallm-csp-probe').catch(()=>{});
   return Promise.race([violation,new Promise(resolve=>setTimeout(()=>resolve(false),3000))]);
  });
  assert.equal(blocked,true);
 }
 await assertBlocked(base);await assertBlocked(base+'studio/index.html#chat');
 assert.deepEqual(outside,[]);
 console.log('PASS: browser CSP blocks an unapproved external fetch in Home and Studio');
 await context.close();
 if(!live){
  // Exercise the actual server/worker lifecycle using a missing optional file;
  // restore the file and check that a user-initiated repair clears the warning.
  async function missingFile(relative,run){
   const path=resolve(root,'KeraLLM',relative),backup=path+'.test-missing';
   await rename(path,backup);let restored=false;
   const restore=async()=>{if(!restored){await rename(backup,path);restored=true;}};
   try{await run(restore);}finally{await restore();}
  }
  await missingFile('studio/learn/font-license.txt',async restore=>{
   const degraded=await browser.newContext(),p=await degraded.newPage();
   try{
    await p.goto(base);
    await p.waitForFunction(()=>document.querySelector('#offline-state').textContent==='Offline shell ready · 1 optional files missing',null,{timeout:90000});
    assert.ok(await p.evaluate(()=>navigator.serviceWorker.controller!==null));
    await degraded.setOffline(true);await p.reload();await p.locator('#cards a').first().waitFor();
    await degraded.setOffline(false);await restore();
    await p.locator('#repair-cache').click();
    await p.waitForFunction(()=>document.querySelector('#offline-state').textContent==='App cache installed',null,{timeout:90000});
   }finally{await degraded.close();}
  });
  await missingFile('studio/index.html',async()=>{
   const incomplete=await browser.newContext(),p=await incomplete.newPage();
   try{
    await p.goto(base);
    await p.waitForFunction(()=>document.querySelector('#offline-state').textContent.includes('installation failed'),null,{timeout:90000});
    assert.equal(await p.evaluate(()=>navigator.serviceWorker.controller),null);
   }finally{await incomplete.close();}
  });
  console.log('PASS: optional asset 404 reported and repaired; missing essential shell prevented activation');
 }
}finally{await browser?.close();server?.kill();}
