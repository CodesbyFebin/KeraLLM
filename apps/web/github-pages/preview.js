const modules=[
 ['KeraChat','message-square','studio/index.html#chat','Chat with real local AI models'],
 ['KeraVoice','mic','studio/index.html#voice','Browser speech capabilities'],
 ['KeraLearn','book-open','studio/learn/index.html','Malayalam lessons, audio and quizzes'],
 ['KeraCreate','sparkles','studio/index.html#create','Creative briefs and text tools'],
 ['KeraAgents','bot','studio/index.html#cowork','Local tasks, agents and knowledge'],
 ['KeraData','database','studio/index.html#data','Dataset registry and provenance'],
 ['KeraLab','flask-conical','studio/index.html#lab','Run local Python and SQL in WASM'],
 ['KeraTrain','cpu','studio/index.html#train','Corpus and training evidence'],
 ['KeraBench','gauge','studio/index.html#bench','Recorded evaluation results'],
 ['KeraHub','globe','studio/index.html#models','Models and browser runtime'],
 ['Document AI','file-text','studio/index.html#cowork','Local document indexing and RAG'],
 ['KeraDocs','file-text','studio/docs/index.html','Search guides, tutorials and API reference'],
 ['Cloud services','shield','server.html','Authenticated server required'],
];
const el=id=>document.getElementById(id);
function link([title,icon,href,desc],card=false){
 const a=document.createElement('a');a.href=href;
 const img=document.createElement('img');img.src='studio/brand/icons/'+icon+'.svg';img.alt='';
 const label=document.createElement(card?'strong':'span');label.textContent=title;
 a.append(img,label);
 if(card){a.className='preview-card';const small=document.createElement('small');small.textContent=desc;a.append(small);}
 return a;
}
el('modules').append(link(['Home','house','./']),...modules.map(m=>link(m)));
function render(){const q=el('search').value.toLowerCase();el('cards').replaceChildren(...modules.filter(m=>(m[0]+' '+m[3]).toLowerCase().includes(q)).map(m=>link(m,true)));}
render();el('search').addEventListener('input',render);
function status(){el('connection').textContent=navigator.onLine?'Online · local-first':'Offline · local only';}
addEventListener('online',status);addEventListener('offline',status);status();
el('capabilities').textContent='WASM: '+(typeof WebAssembly==='object'?'available':'unavailable')+' · WebGPU: '+(navigator.gpu?'API present':'unavailable')+' · Native Prompt API: '+(globalThis.LanguageModel?'API present':'unavailable')+' · Cross-origin isolation: '+(globalThis.crossOriginIsolated?'enabled':'off')+' · ONNX / GGUF: single-threaded';
navigator.storage?.estimate().then(({usage,quota})=>{el('storage').textContent=Number.isFinite(usage)&&Number.isFinite(quota)?Math.round(usage/1048576)+' MiB used / '+Math.round(quota/1048576)+' MiB quota':'Storage estimate unavailable';}).catch(()=>{el('storage').textContent='Storage estimate unavailable';});
// Registration resolving does not mean installation succeeded. Ask the actual
// controlling worker for cache completeness, and report install failure/timeout.
const cacheLabel=el('offline-state'),repair=el('repair-cache');
let serial=0,installTimer;
function messageWorker(type){
 const controller=navigator.serviceWorker.controller;
 if(!controller)return Promise.reject(Error('No active offline worker'));
 return new Promise((resolve,reject)=>{
  const channel=new MessageChannel();
  const timer=setTimeout(()=>{channel.port1.close();reject(Error('Offline worker did not respond'));},type==='cache-repair'?120000:15000);
  channel.port1.onmessage=event=>{clearTimeout(timer);channel.port1.close();event.data?.error?reject(Error(event.data.error)):resolve(event.data);};
  controller.postMessage({type},[channel.port2]);
 });
}
async function report(type='cache-status'){
 const current=++serial;repair.disabled=true;
 try{
  const state=await messageWorker(type);if(current!==serial)return;
  if(!Number.isInteger(state.requiredMissing)||!Number.isInteger(state.optionalMissing))throw Error('Invalid offline cache status');
  const missing=state.requiredMissing+state.optionalMissing;
  cacheLabel.textContent=state.requiredMissing?'Offline shell incomplete · '+missing+' files missing':state.optionalMissing?'Offline shell ready · '+state.optionalMissing+' optional files missing':'App cache installed';
  repair.hidden=!missing;
 }catch(e){if(current===serial){cacheLabel.textContent='Offline cache status unavailable: '+e.message;repair.hidden=false;}}
 finally{if(current===serial)repair.disabled=false;}
}
repair.onclick=()=>{if(navigator.serviceWorker.controller){cacheLabel.textContent='Repairing offline cache…';report('cache-repair');}else location.reload();};
function watch(worker){
 if(!worker)return;
 cacheLabel.textContent=navigator.serviceWorker.controller?'Updating offline cache…':'Installing offline cache…';
 clearTimeout(installTimer);
 installTimer=setTimeout(()=>{if(worker.state!=='activated'){cacheLabel.textContent='Offline cache installation taking longer than expected · retry if needed';repair.hidden=false;}},45000);
 const changed=()=>{
  if(worker.state==='redundant'){clearTimeout(installTimer);cacheLabel.textContent=navigator.serviceWorker.controller?'Offline update failed · previous cache retained':'Offline cache installation failed · reload to retry';repair.hidden=false;}
  if(worker.state==='activated'){clearTimeout(installTimer);if(navigator.serviceWorker.controller)report();}
 };
 worker.addEventListener('statechange',changed);changed();
}
if('serviceWorker'in navigator){
 navigator.serviceWorker.addEventListener('controllerchange',()=>{clearTimeout(installTimer);report();});
 navigator.serviceWorker.register('kerallm-sw.js',{scope:'./'}).then(reg=>{
  reg.addEventListener('updatefound',()=>watch(reg.installing));
  if(reg.installing||reg.waiting)watch(reg.installing||reg.waiting);else if(navigator.serviceWorker.controller)report();
  else {cacheLabel.textContent='Waiting for offline worker to control this page…';installTimer=setTimeout(()=>{if(!navigator.serviceWorker.controller){cacheLabel.textContent='Offline worker not controlling this page · reload to retry';repair.hidden=false;}},15000);}
 }).catch(e=>{cacheLabel.textContent='Offline cache unavailable: '+e.message;repair.hidden=false;});
 addEventListener('online',()=>{if(navigator.serviceWorker.controller)report();});
}else cacheLabel.textContent='Offline cache unsupported';
