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
el('capabilities').textContent='WASM: '+(typeof WebAssembly==='object'?'available':'unavailable')+' · WebGPU: '+(navigator.gpu?'API present':'unavailable')+' · Native Prompt API: '+(globalThis.LanguageModel?'API present':'unavailable');
navigator.storage?.estimate().then(({usage,quota})=>{el('storage').textContent=Number.isFinite(usage)&&Number.isFinite(quota)?Math.round(usage/1048576)+' MiB used / '+Math.round(quota/1048576)+' MiB quota':'Storage estimate unavailable';}).catch(()=>{el('storage').textContent='Storage estimate unavailable';});
if('serviceWorker'in navigator){navigator.serviceWorker.register('kerallm-sw.js',{scope:'./'}).then(()=>navigator.serviceWorker.ready).then(()=>{el('offline-state').textContent='App cache installed';}).catch(e=>{el('offline-state').textContent='Offline cache unavailable: '+e.message;});}else el('offline-state').textContent='Offline cache unsupported';
