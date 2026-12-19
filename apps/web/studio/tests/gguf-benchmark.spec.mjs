import {test,expect} from '@playwright/test';
import {readdir} from 'node:fs/promises';
import {GGUF_CANDIDATE} from '../hybrid.mjs';

test('pinned 135M GGUF: real CPU-WASM generation timings while offline',async({page,context},testInfo)=>{
 const file=process.env.KERALLM_GGUF_BENCH_PATH;
 test.skip(!file,'Supply the pinned SmolLM2 GGUF artifact via KERALLM_GGUF_BENCH_PATH');
 await page.goto('/studio/index.html');
 await page.evaluate(()=>navigator.serviceWorker.ready);
 const assets=await readdir(new URL('../../public/studio/assets/',import.meta.url));
 const module=assets.find(n=>/^esm-.*\.js$/.test(n));
 const binary=assets.find(n=>/^wllama-.*\.wasm$/.test(n));
 expect(module).toBeTruthy();expect(binary).toBeTruthy();
 await page.evaluate(()=>{const f=document.createElement('input');f.type='file';f.id='benchFile';document.body.append(f);});
 await page.locator('#benchFile').setInputFiles(file);
 await context.setOffline(true);
 const report=await page.evaluate(async({module,binary,expected})=>{
   const {Wllama}=await import('/studio/assets/'+module);
   const model=document.querySelector('#benchFile').files[0];
   const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await model.arrayBuffer()))].map(b=>b.toString(16).padStart(2,'0')).join('');
   if(model.size!==expected.size||hash!==expected.sha256)throw Error('Pinned GGUF identity mismatch');
   const engine=new Wllama({default:'/studio/assets/'+binary});
   const start=performance.now();
   try{
     await engine.loadModel([model],{n_threads:1,n_ctx:2048,n_gpu_layers:0});
     const loadMs=performance.now()-start, runs=[];
     for(const prompt of ['Say hello in one short sentence.','നമസ്കാരം']){
       const started=performance.now();let first=null,text='',timings=null,finish=null;
       const stream=await engine.createChatCompletion({messages:[{role:'user',content:prompt}],max_tokens:50,stream:true,temperature:0,timings_per_token:true,return_tokens:true,cache_prompt:false});
       for await(const part of stream){
         const delta=part.choices?.[0]?.delta?.content||'';
         if(delta){first??=performance.now();text+=delta;}
         if(part.timings)timings=part.timings;
         if(part.choices?.[0]?.finish_reason)finish=part.choices[0].finish_reason;
       }
       runs.push({prompt,text,timings,finish,firstVisibleTextMs:first===null?null:first-started,totalMs:performance.now()-started});
     }
     return {model:expected.name,bytes:model.size,sha256:hash,threads:1,gpuLayers:0,loadMs,runs,browser:navigator.userAgent,hardwareConcurrency:navigator.hardwareConcurrency,online:navigator.onLine};
   }finally{await engine.exit();}
 },{module,binary,expected:GGUF_CANDIDATE});
 await testInfo.attach('gguf-measurements.json',{body:JSON.stringify(report,null,2),contentType:'application/json'});
 console.log(JSON.stringify(report));
 expect(report.online).toBe(false);
 for(const run of report.runs){
   expect(run.text.trim()).not.toBe('');
   expect(run.firstVisibleTextMs).toBeGreaterThan(0);
   expect(run.timings.predicted_n).toBeGreaterThan(0);
   expect(run.timings.predicted_per_second).toBeGreaterThan(0);
 }
 // This is an execution benchmark. It does not score Malayalam fluency.
});
