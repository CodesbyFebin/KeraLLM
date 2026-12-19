/** Broker a one-shot Python run to an opaque-origin frame. The broker's only
 * fetches are a fixed list of same-origin runtime files, never notebook URLs.
 */
const runtimeFiles=['python/pyodide.asm.js','python/pyodide.js','lab-worker.js','python/pyodide.asm.wasm','python/python_stdlib.zip','python/pyodide-lock.json'];
/** @param {string|URL} sandboxURL */
export function createNotebookRunner(sandboxURL){
 const url=new URL(sandboxURL,location.href);
 if(url.origin!==location.origin||!url.pathname.endsWith('/studio/lab-sandbox.html')||url.search||url.hash)throw Error('Invalid notebook sandbox URL');
 const frame=document.createElement('iframe');
 frame.hidden=true;frame.title='Isolated Python execution';frame.sandbox='allow-scripts';frame.referrerPolicy='no-referrer';
 const abort=new AbortController();let port,terminated=false,started=false,ready=false,launch;
 /** @type {{onmessage:((event:{data:{type:string,text:string}})=>void)|null,onerror:((event:{message:string})=>void)|null,terminate:()=>void,postMessage:(data:{cells:string[],dataset:unknown[]})=>void}} */
 const runner={onmessage:null,onerror:null,terminate(){if(terminated)return;terminated=true;abort.abort();port?.close();frame.remove();},postMessage(data){
  if(terminated||started)throw Error('Notebook sandbox accepts one run');started=true;
  const cells=data?.cells,dataset=data?.dataset;
  if(!Array.isArray(cells)||cells.length>50||cells.some(c=>typeof c!=='string'||c.length>50000)||!Array.isArray(dataset)||dataset.length>50000)throw Error('Invalid notebook input');
  launch=async()=>{
   try{
    const files=await Promise.all(runtimeFiles.map(async name=>{
     const response=await fetch(new URL(name,url),{signal:abort.signal,credentials:'omit',redirect:'error'});
     if(!response.ok)throw Error('Notebook runtime '+name+' HTTP '+response.status);
     return response.arrayBuffer();
    }));
    if(terminated)return;
    const channel=new MessageChannel();port=channel.port1;
    port.onmessage=({data})=>{
     if(terminated||!data||!['output','ready','done','error'].includes(data.type))return;
     runner.onmessage?.({data:{type:data.type,text:String(data.text??'').slice(0,200000)}});
    };
    frame.contentWindow.postMessage({type:'kerallm-notebook-run-v1',cells,dataset,files},'*',[channel.port2,...files]);
   }catch(e){if(!terminated)runner.onerror?.({message:String(e.message||e)});}
  };
  if(ready)void launch();
 }};
 function receive(event){
  if(terminated||event.source!==frame.contentWindow||event.origin!=='null'||event.data?.type!=='kerallm-notebook-ready-v1')return;
  window.removeEventListener('message',receive);ready=true;if(launch)void launch();
 }
 window.addEventListener('message',receive);
 abort.signal.addEventListener('abort',()=>window.removeEventListener('message',receive),{once:true});
 // Fetch the exact cached sandbox document in the parent. A navigation by
 // an opaque iframe can bypass service-worker control when offline.
 void fetch(url,{signal:abort.signal,credentials:'omit',redirect:'error'}).then(async response=>{
  if(!response.ok)throw Error('Notebook sandbox HTTP '+response.status);
  const html=await response.text();
  if(terminated)return;
  frame.srcdoc=html;document.body.append(frame);
 }).catch(e=>{if(!terminated)runner.onerror?.({message:String(e.message||e)});});
 return runner;
}
