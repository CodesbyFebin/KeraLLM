import {startMicWaveform} from './mic-waveform.mjs';
import {all,put,remove} from './storage.js';
import {transformers} from './engines.js';
import {ingest,ingestPages,retrieve} from './rag.js';
const $=id=>document.getElementById(id);
const report=(id,text)=>{$(id).textContent=text;};
const button=(text,action)=>{const b=document.createElement('button');b.type='button';b.textContent=text;b.onclick=()=>Promise.resolve().then(action).catch(e=>report('coworkStatus',e.message));return b;};
const groups=['projects','skills','agents','tasks'];
let actions, ticking=false, generation=0, audioURL, remoteBusy=false, recording=null, recorder=null, stopMicWaveform=()=>{};
let lastTranscript=null,lastCloudResult=null,remoteController=null;
const records=async group=>(await all('workspace')).filter(x=>x.kind==='cowork:'+group).sort((a,b)=>b.created-a.created);
const download=(name,value,type='application/json')=>{const url=URL.createObjectURL(value instanceof Blob?value:new Blob([value],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
function tab(name){for(const b of $('coworkTabs').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.tab===name));for(const el of $('cowork').querySelectorAll('[data-cowork-tab]'))el.hidden=el.dataset.coworkTab!==name;}
async function render(group){
 const target=$('cw-'+group+'-list');target.replaceChildren();
 const rows=await records(group);
 if(!rows.length){target.textContent='No saved '+group+'.';return;}
 for(const row of rows){
  const card=document.createElement('article');card.className='cw-record';
  const h=document.createElement('strong');h.textContent=row.name;const p=document.createElement('p');p.textContent=row.body;card.append(h,p);
  if(group==='tasks'){
   const status=document.createElement('p');status.textContent=new Date(row.due).toLocaleString()+' · '+row.state+(row.error?' · '+row.error:'');card.append(status);
   if(row.output){const output=document.createElement('pre');output.textContent=row.output;card.append(output);}
   if(row.state==='pending'||row.state==='failed')card.append(button('Run locally now',()=>execute(row)));if(row.state==='running'&&ticking)card.append(button('Stop local task',()=>actions.stopTask()));
  }else{card.append(button('Use in KeraChat',()=>actions.stage(row.body)),button('Export JSON',()=>download('kerallm-'+group+'.json',JSON.stringify(row,null,2))));}
  card.append(button('Delete',async()=>{if(row.state==='running'||ticking&&group==='tasks')throw Error('Wait for the active task to finish');await remove('workspace',row.id);await render(group);}));target.append(card);
 }
}
async function save(group,event){
 event.preventDefault();const form=event.currentTarget;const data=new FormData(form);const name=String(data.get('name')).trim(),body=String(data.get('body')).trim();if(!name||!body)throw Error('Name and prompt are required');
 const row={id:'cw-'+crypto.randomUUID(),kind:'cowork:'+group,name,body,created:Date.now()};
 if(group==='tasks'){const due=new Date(String(data.get('due'))).getTime();if(!Number.isFinite(due))throw Error('Choose a valid local date/time');Object.assign(row,{due,state:'pending'});}
 await put('workspace',row);form.reset();await render(group);report('coworkStatus','Saved on this device.');
}
async function execute(row){
 if(ticking||!actions.available())return report('coworkStatus','A local operation is already running.');
 ticking=true;const epoch=generation;
 try{
  // Claim the job across tabs where Web Locks is supported; without it, no automatic runs.
  const run=async()=>{
   const fresh=(await records('tasks')).find(x=>x.id===row.id);
   if(!fresh||!['pending','failed'].includes(fresh.state))return;
   if(!actions.canRun())throw Error('Enable model downloads or import a GGUF before running local tasks.');
   await put('workspace',{...fresh,state:'running',error:''});await render('tasks');report('coworkStatus','Starting actual local inference…');
   try{const output=await actions.runLocal(fresh.body,p=>report('coworkStatus',p));
    if(epoch===generation)await put('workspace',{...fresh,state:'completed',output,error:'',finished:Date.now()});
   }catch(e){if(epoch===generation)await put('workspace',{...fresh,state:'failed',error:String(e.message||e).slice(0,300)});}
   if(epoch===generation){await render('tasks');report('coworkStatus','Local task finished; see recorded result.');}
  };
  if(navigator.locks)await navigator.locks.request('kerallm-cowork-scheduler',{ifAvailable:true},async lock=>{if(lock)await run();else report('coworkStatus','Another browser tab is running a task.');});
  else await run();
 }finally{ticking=false;}
}
async function tick(){
 if(!$('cw-auto').checked||!navigator.locks||!actions.available()||!actions.canRun()||ticking)return;
 const due=(await records('tasks')).filter(r=>r.state==='pending'&&r.due<=Date.now()).sort((a,b)=>a.due-b.due)[0];if(due)await execute(due);
}
async function remote(path,payload,method=payload===undefined?'GET':'POST',binary=false){
 if(document.querySelector('meta[name=kerallm-static-preview]'))throw Error('This feature requires the authenticated KeraLLM server; GitHub Pages hosts local tools only.');
 if(!$('cloudConsent').checked||!navigator.onLine)throw Error('Enable cloud consent in Settings and connect to the internet.');
 const token=$('token').value;if(!token)throw Error('Enter your gateway bearer token in Settings.');
 const opts={method,headers:{authorization:'Bearer '+token},cache:'no-store',signal:remoteController?.signal};
 if(payload instanceof FormData)opts.body=payload;else if(payload!==undefined){opts.headers['content-type']='application/json';opts.body=JSON.stringify(payload);}
 const response=await fetch('/api/cowork/'+path,opts);if(!response.ok){let detail='';try{const body=await response.json();if(typeof body.detail==='string')detail=' · '+body.detail;}catch{}throw Error('Gateway HTTP '+response.status+detail);}return binary?response.blob():response.json();
}
const speechActions=['sarvamChat','sarvamSpeak','sarvamSTT','sarvamVoice'];
function remoteAction(status,fn){return async()=>{
 if(remoteBusy){report(status,'Another gateway request is running.');return;}
 remoteBusy=true;const epoch=generation,controller=new AbortController();remoteController=controller;
 const speech=status==='cw-sarvam-status';
 if(speech){$('sarvamPanel').setAttribute('aria-busy','true');$('sarvamPending').hidden=false;for(const id of speechActions)$(id).disabled=true;}
 report(status,'Calling configured gateway…');
 try{const message=await fn();if(epoch===generation)report(status,typeof message==='string'?message:'Completed · response received from gateway.');}
 catch(e){if(epoch===generation)report(status,e.message);}
 finally{remoteController=null;remoteBusy=false;if(speech){$('sarvamPanel').setAttribute('aria-busy','false');$('sarvamPending').hidden=true;for(const id of speechActions)$(id).disabled=false;}}
};}
async function loadConnectors(){
 const result=await remote('connectors');report('cw-connectors-result',result.sarvam_configured?'Sarvam key configured (not a live health check).':'Sarvam API key not configured on server.');
 const sel=$('cw-connector-name');sel.replaceChildren();for(const item of result.custom){const option=document.createElement('option');option.value=item.name;option.textContent=item.name+' · '+item.method;sel.append(option);}
 if(!result.custom.length)report('cw-custom-result','No operator-configured custom APIs.');
}
function playAudio(audio){
 if(audioURL)URL.revokeObjectURL(audioURL);
 const bytes=Uint8Array.from(atob(audio.audio),c=>c.charCodeAt(0));audioURL=URL.createObjectURL(new Blob([bytes],{type:audio.mime}));
 const player=$('sarvamAudio'),url=audioURL,identity=[audio.language,audio.speaker,audio.model].filter(v=>typeof v==='string').join(' · ');
 report('sarvamAudioMetadata',identity);player.onloadedmetadata=()=>{if(audioURL===url&&Number.isFinite(player.duration))report('sarvamAudioMetadata',identity+' · '+player.duration.toFixed(1)+' s');};
 player.src=url;player.hidden=false;$('sarvamDownloadAudio').disabled=false;
}
function clearCloudResult(){lastCloudResult=null;report('cw-cloud-output','');for(const id of ['cw-ocr-index','cw-cloud-export','cw-xlsx','cw-pdf'])$(id).disabled=true;}
function selectedCloudJob(){const id=$('cw-cloud-job').value;if(!/^[0-9a-f-]{36}$/i.test(id))throw Error('Select a document job.');return id;}
async function cloudJobs(selected){const rows=await remote('sarvam/document');const sel=$('cw-cloud-job');sel.replaceChildren();const empty=new Option('Select a job','');sel.add(empty);for(const row of rows)sel.add(new Option(row.operation+' · '+new Date(row.created*1000).toLocaleString()+' · '+row.id.slice(0,8),row.id));if(selected)sel.value=selected;clearCloudResult();return rows;}
function renderCloudResult(id,result){clearCloudResult();lastCloudResult={id,...result};if(result.pages){report('cw-cloud-output',result.pages.map(p=>'Page '+p.page+'\n'+p.text).join('\n\n'));$('cw-ocr-index').disabled=!result.pages.some(p=>p.text.trim());$('cw-pdf').disabled=result.status!=='completed';$('cw-cloud-export').disabled=false;}else if(result.result){report('cw-cloud-output',JSON.stringify({result:result.result,annotations:result.annotations},null,2));$('cw-xlsx').disabled=result.status!=='completed';$('cw-cloud-export').disabled=false;}else report('cw-cloud-output','Job state: '+result.status);return 'Provider state: '+result.status+(result.status==='partially_completed'?' · incomplete output; check missing pages.':'');}
function cloudForm(){const file=$('cw-cloud-doc').files[0];if(!file)throw Error('Select the original PDF, PNG or JPEG.');if(file.size>12*1024*1024)throw Error('Document limit: 12 MiB.');const data=new FormData();data.append('file',file);return data;}
async function docs(){const rows=await all('docs');const target=$('cw-docs');target.replaceChildren();for(const row of rows){const line=document.createElement('div');line.className='cw-record';line.append(document.createTextNode(row.name+' · '+row.entries.length+' indexed excerpts '),button('Delete',async()=>{await remove('docs',row.id);await docs();}));target.append(line);}if(!rows.length)target.textContent='No indexed documents.';}
async function runDocument(operation){if(!$('downloads').checked)throw Error('Enable browser model downloads in Settings.');return actions.exclusive(operation);}
export async function resetCowork(){generation++;remoteController?.abort();stopMicWaveform();if(recorder?.state==='recording')recorder.stop();recording=null;lastTranscript=null;for(const id of ['sarvamExportTranscript','sarvamExportText','sarvamDownloadAudio'])$(id).disabled=true;$('cw-cloud-doc').value='';$('cw-cloud-job').replaceChildren(new Option('Select a job',''));clearCloudResult();report('cw-cloud-status','');$('sarvamFile').value='';$('cw-token-file').value='';$('cw-document').value='';report('cw-record-status','');$('cw-auto').checked=false;for(const group of groups)await render(group);await docs();for(const id of ['cw-doc-result','cw-token-result','sarvamResult','sarvamAudioMetadata','cw-custom-result','cw-connectors-result','cw-sarvam-status','cw-token-status','cw-doc-status','coworkStatus'])report(id,'');for(const id of ['cw-doc-query','cw-token-input','sarvamText','cw-payload'])$(id).value='';$('sarvamAudio').removeAttribute('src');$('sarvamAudio').hidden=true;if(audioURL)URL.revokeObjectURL(audioURL);audioURL=null;}
export async function initCowork(deps){
 actions=deps;
 if(document.querySelector('meta[name=kerallm-static-preview]'))$('sarvamAvailability').textContent='GitHub Pages is local-only. Sarvam speech and chat require a separately deployed authenticated gateway. No text or audio is uploaded by this preview.';
 window.addEventListener('pagehide',()=>{if(recorder?.state==='recording')recorder.stop();stopMicWaveform();});
 window.addEventListener('hashchange',()=>{if(!['voice','sarvam'].includes(location.hash.slice(1))&&recorder?.state==='recording')recorder.stop();});
 for(const b of $('coworkTabs').querySelectorAll('button'))b.onclick=()=>tab(b.dataset.tab);
 for(const group of groups){$('cw-'+group+'-form').onsubmit=e=>save(group,e).catch(err=>report('coworkStatus',err.message));await render(group);}
 $('cw-new-chat').onclick=actions.newChat;
 $('cw-connect').onclick=remoteAction('cw-connect-status',loadConnectors);
 $('cw-custom-run').onclick=remoteAction('cw-custom-status',async()=>{if(!$('cw-connector-name').value)throw Error('Refresh configured connectors first.');const payload=JSON.parse($('cw-payload').value||'{}');const r=await remote('custom',{name:$('cw-connector-name').value,payload});report('cw-custom-result',JSON.stringify(r.data,null,2));});
 $('cw-auto').onchange=()=>{if($('cw-auto').checked&&!navigator.locks){$('cw-auto').checked=false;report('coworkStatus','Automatic tasks require Web Locks support.');}else report('coworkStatus',$('cw-auto').checked?'Automatic local execution while this tab stays open.':'Automatic execution paused.');};
 setInterval(()=>tick().catch(e=>report('coworkStatus',e.message)),5000);
 // Interrupted runs are never marked completed; allow explicit retry once no tab holds the lock.
 $('cw-recover').onclick=async()=>{if(!navigator.locks) return report('coworkStatus','Close other tabs before deleting interrupted tasks.');await navigator.locks.request('kerallm-cowork-scheduler',{ifAvailable:true},async lock=>{if(!lock)return report('coworkStatus','A task is still active.');for(const row of await records('tasks'))if(row.state==='running')await put('workspace',{...row,state:'failed',error:'Interrupted before completion; retry manually.'});await render('tasks');});};
 $('sarvamChat').onclick=remoteAction('cw-sarvam-status',async()=>{const result=await remote('sarvam/chat',{text:$('sarvamText').value});report('sarvamResult',result.text+'\n\n'+result.model+' · API token usage: '+JSON.stringify(result.usage));});
 $('sarvamRecord').onclick=async()=>{if(recorder)return;let stream;const epoch=generation;try{if(!navigator.mediaDevices?.getUserMedia||!globalThis.MediaRecorder)throw Error('Microphone recording is unavailable.');$('sarvamRecord').disabled=true;stream=await navigator.mediaDevices.getUserMedia({audio:true});if(epoch!==generation||!['voice','sarvam'].includes(location.hash.slice(1))){stream.getTracks().forEach(track=>track.stop());$('sarvamRecord').disabled=false;return;}recording=null;$('sarvamFile').value='';const chunks=[];recorder=new MediaRecorder(stream);const active=recorder;let timer;active.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};active.onstop=()=>{clearTimeout(timer);stopMicWaveform();stream.getTracks().forEach(track=>track.stop());recorder=null;$('sarvamRecord').disabled=false;$('sarvamRecordStop').disabled=true;if(epoch!==generation)return;const type=active.mimeType||'audio/webm';const ext=type.includes('mp4')?'m4a':type.includes('ogg')?'ogg':'webm';recording=new File(chunks,'voice.'+ext,{type});report('cw-record-status','Recording kept in memory. Select Transcribe or Voice agent to send it.');};active.onerror=()=>{if(active.state!=='inactive')active.stop();report('cw-record-status','Recording failed.');};active.start();stopMicWaveform=startMicWaveform(stream,$('sarvamWaveform'));$('sarvamRecordStop').disabled=false;report('cw-record-status','Recording locally; no audio sent.');timer=setTimeout(()=>{if(active.state!=='inactive')active.stop();},30000);}catch(e){stopMicWaveform();stream?.getTracks().forEach(track=>track.stop());recorder=null;$('sarvamRecord').disabled=false;report('cw-record-status',e.message);}};
 $('sarvamRecordStop').onclick=()=>{if(recorder?.state==='recording')recorder.stop();};
 $('sarvamStyle').onchange=()=>{$('sarvamPace').value=$('sarvamStyle').value;};
 $('sarvamSpeak').onclick=remoteAction('cw-sarvam-status',async()=>playAudio(await remote('sarvam/speech',{text:$('sarvamText').value,language:$('sarvamLanguage').value,speaker:$('sarvamSpeaker').value,pace:Number($('sarvamPace').value),pitch:Number($('sarvamPitch').value)})));
 $('sarvamDownloadAudio').onclick=()=>{if(audioURL){const a=document.createElement('a');a.href=audioURL;a.download='kerallm-speech.wav';a.click();}};
 $('sarvamExportTranscript').onclick=()=>{if(lastTranscript)download('kerallm-transcript.json',JSON.stringify(lastTranscript,null,2));};
 $('sarvamExportText').onclick=()=>{if(lastTranscript)download('kerallm-transcript.txt',lastTranscript.text,'text/plain;charset=utf-8');};
 for(const [id,path] of [['sarvamSTT','transcribe'],['sarvamVoice','voice']])$(id).onclick=remoteAction('cw-sarvam-status',async()=>{const file=$('sarvamFile').files[0]||recording;if(!file)throw Error('Select a recording of up to 30 seconds.');const data=new FormData();data.append('file',file);if(path==='transcribe'){data.append('mode',$('sarvamMode').value);data.append('language',$('sarvamLanguage').value);}const result=await remote('sarvam/'+path,data);lastTranscript=path==='transcribe'?result:{text:result.transcript,model:'saaras:v4',mode:'transcribe'};$('sarvamExportTranscript').disabled=false;$('sarvamExportText').disabled=false;report('sarvamResult',result.transcript?result.transcript+'\n\n'+result.text+'\n\n'+result.model+' · '+JSON.stringify(result.usage):result.text+'\n\n'+[result.language_code,result.model,result.mode].filter(Boolean).join(' · '));if(result.speech)playAudio(result.speech);});
 for(const [id,operation] of [['cw-ocr','parse'],['cw-extract','extract']])$(id).onclick=remoteAction('cw-cloud-status',async()=>{const data=cloudForm();if(!confirm('Send this document to Sarvam Document AI? Provider charges and retention may apply.'))return 'Submission cancelled.';data.append('operation',operation);data.append('language',$('cw-cloud-lang').value);if(operation==='extract')data.append('schema',$('cw-cloud-schema').value);const result=await remote('sarvam/document',data);await cloudJobs(result.id);return 'Job submitted. Select Refresh result to check processing.';});
 $('cw-cloud-list').onclick=remoteAction('cw-cloud-status',async()=>{await cloudJobs();return 'Loaded your gateway-owned jobs.';});
 $('cw-cloud-job').onchange=clearCloudResult;
 $('cw-cloud-result').onclick=remoteAction('cw-cloud-status',async()=>{const id=selectedCloudJob();const result=await remote('sarvam/document/'+id);if($('cw-cloud-job').value!==id)return 'Job selection changed.';return renderCloudResult(id,result);});
 $('cw-cloud-forget').onclick=remoteAction('cw-cloud-status',async()=>{const id=selectedCloudJob();if(!confirm('Forget this gateway job mapping? This does not delete data at Sarvam.'))return 'Cancelled.';await remote('sarvam/document/'+id,undefined,'DELETE');await cloudJobs();return 'Gateway job forgotten. Provider retention still applies.';});
 $('cw-cloud-export').onclick=()=>{if(lastCloudResult)download('kerallm-document-result.json',JSON.stringify(lastCloudResult,null,2));};
 $('cw-ocr-index').onclick=async()=>{try{const result=lastCloudResult;if(!result?.pages)throw Error('Load OCR results first.');await runDocument(async()=>{const count=await ingestPages('OCR '+result.id.slice(0,8),result.pages,p=>report('cw-cloud-status',p.status));await docs();report('cw-cloud-status','Indexed '+count+' OCR excerpts locally with page citations.');});}catch(e){report('cw-cloud-status',e.message);}};
 $('cw-xlsx').onclick=remoteAction('cw-cloud-status',async()=>{const id=selectedCloudJob();download('kerallm-extract.xlsx',await remote('sarvam/document/'+id+'/xlsx',undefined,'GET',true));});
 $('cw-pdf').onclick=remoteAction('cw-cloud-status',async()=>{const id=selectedCloudJob();download('kerallm-searchable.pdf',await remote('sarvam/document/'+id+'/pdf',cloudForm(),'POST',true));});
 $('cw-index').onclick=async()=>{try{const file=$('cw-document').files[0];if(!file||! /\.(txt|md|pdf)$/i.test(file.name))throw Error('Choose a supported text, Markdown or PDF document.');await runDocument(async()=>{const count=await ingest(file,p=>report('cw-doc-status',p.status));report('cw-doc-status','Indexed '+count+' real excerpts.');await docs();});}catch(e){report('cw-doc-status',e.message);}};
 $('cw-search-doc').onclick=async()=>{try{const q=$('cw-doc-query').value.trim();if(!q)throw Error('Enter a search query.');await runDocument(async()=>{const rows=await retrieve(q,p=>report('cw-doc-status',p.status));report('cw-doc-result',rows.map(r=>r.name+' · page '+r.page+' · cosine '+r.score.toFixed(4)+'\n'+r.text).join('\n\n')||'No indexed documents.');report('cw-doc-status','Local retrieval complete.');});}catch(e){report('cw-doc-status',e.message);}};
 $('cw-doc-chat').onclick=()=>{const q=$('cw-doc-query').value.trim();if(q)actions.stage(q,true);};
 $('cw-token-go').onclick=async()=>{try{const file=$('cw-token-file').files[0];if(!file&&!$('downloads').checked)throw Error('Enable browser model downloads in Settings or import a local tokenizer.');const input=$('cw-token-input').value;if(!input.trim())throw Error('Enter text to tokenize.');await actions.exclusive(async()=>{report('cw-token-status','Loading actual tokenizer…');const t=await transformers();let tokenizer,model;if(file){if(file.size>16*1024*1024)throw Error('Tokenizer file limit is 16 MiB.');const data=JSON.parse(await file.text());if(!data.model||!data.version)throw Error('Expected a Hugging Face tokenizer.json.');tokenizer=new t.PreTrainedTokenizer(data,{});model=file.name;}else{model='onnx-community/SmolLM2-135M-Instruct-ONNX';tokenizer=await t.AutoTokenizer.from_pretrained(model);}const ids=tokenizer.encode(input,{add_special_tokens:false});const words=input.trim().split(/\s+/u).length;report('cw-token-result',JSON.stringify({model,tokens:ids.length,words,tokens_per_word:ids.length/words,ids},null,2));report('cw-token-status','Measured with the selected tokenizer.');});}catch(e){report('cw-token-status',e.message);}};
 $('cw-token-export').onclick=()=>{if($('cw-token-result').textContent)download('kerallm-tokenization.json',$('cw-token-result').textContent);};
 await docs();tab('projects');
 window.addEventListener('hashchange',()=>{if(location.hash==='#document')docs().catch(e=>report('cw-doc-status',e.message));});
}
