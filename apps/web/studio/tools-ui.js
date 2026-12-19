import {normalizeMalayalam,parseAmount,parseDate,lookup,dailyWord,shapingCases,extractSentences,transliterateKnown} from './language-tools.mjs';
import {templates,draftTemplate} from './drafts.mjs';
import {recommend,modelDetails} from './model-guidance.mjs';
import {diagnostic,diagnostics} from './local-observability.mjs';
import {all,put,remove} from './storage.js';
const $=id=>document.getElementById(id);
const node=(tag,text)=>{const el=document.createElement(tag);el.textContent=text;return el;};
function file(name,content,type='application/json'){const url=URL.createObjectURL(new Blob([content],{type}));const a=node('a','');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
let installEvent,battery,sessionUsage=[],speechRun=0,total={requests:0,knownTokenRequests:0,tokens:0,outputBytes:0,elapsedMs:0};
export function batteryLevel(){return battery?.level;}
export function addUsage(row){total.requests++;total.outputBytes+=row.outputBytes;total.elapsedMs+=row.elapsedMs;if(row.tokens!==null){total.knownTokenRequests++;total.tokens+=row.tokens;}sessionUsage.push(row);if(sessionUsage.length>100)sessionUsage.shift();const latest=sessionUsage.at(-1);$('usageMeter').textContent=total.requests+' completed or failed requests · total '+total.elapsedMs+' ms · '+total.tokens+' reported tokens across '+total.knownTokenRequests+' requests · '+total.outputBytes+' output bytes · latest '+latest.elapsedMs+' ms · '+(latest.tokens??'token count unavailable')+' tokens · '+latest.outputBytes+' UTF-8 output bytes · battery change '+(latest.batteryDeltaPercentagePoints===null?'unavailable':latest.batteryDeltaPercentagePoints+' percentage points')+'. Output size is not network usage.';}
export function resetUsage(){sessionUsage=[];total={requests:0,knownTokenRequests:0,tokens:0,outputBytes:0,elapsedMs:0};$('usageMeter').textContent='No requests recorded this session.';}
export async function recordError(code){try{await put('workspace',diagnostic(code));const records=(await all('workspace')).filter(r=>r.id.startsWith('diagnostic:')).sort((a,b)=>b.at.localeCompare(a.at));for(const item of records.slice(100))await remove('workspace',item.id);await renderErrors();}catch{/* unavailable storage must not recursively log */}}
async function renderErrors(){const records=diagnostics(await all('workspace'));$('localErrors').textContent=records.length?JSON.stringify(records,null,2):'No local diagnostics.';}
function setOutput(id,fn){try{$(id).textContent=fn();}catch(e){$(id).textContent=e.message;}}
async function probe(){
 $('deviceResult').textContent='Checking device…';let adapter=null;
 try{adapter=await navigator.gpu?.requestAdapter();}catch{}
 const r=recommend({adapter:!!adapter,shaderF16:!!adapter?.features.has('shader-f16'),ram:navigator.deviceMemory});
 $('deviceResult').textContent='RAM estimate: '+(navigator.deviceMemory??'unavailable')+' GiB; WebGPU adapter: '+(adapter?'available':'unavailable')+'. Recommendation: '+r.model+'. Hardware estimates are not guaranteed capacity.';
 if(r.provider==='webllm'){
  try{const {prebuiltAppConfig}=await import('@mlc-ai/web-llm');const m=prebuiltAppConfig.model_list.find(x=>x.model_id===r.model);if(m)$('deviceResult').textContent+=' Catalog VRAM estimate: '+m.vram_required_MB+' MB (not download size). Source: '+m.model;}
  catch{}
 }
 $('deviceResult').textContent+=' Exact download size is unavailable; approval in Settings is still required.';
 $('applyRecommendation').disabled=false;$('applyRecommendation').onclick=()=>{if($('lowMemory').checked){$('deviceResult').textContent='Disable low-memory mode before changing engines.';return;}$('provider').value=r.provider;if(r.provider==='webllm'){$('gpuModel').value=r.model;$('gpuModel').dispatchEvent(new Event('change'));}updateModelCard();$('deviceResult').textContent+=' Selected; no model download started.';};
}
function updateModelCard(){const provider=$('provider').value;$('activeModel').textContent=modelDetails(provider,$('gpuModel').value);if(provider==='webllm')$('activeModel').textContent+=' Selected ID: '+$('gpuModel').value;}
function stopSpeech(){speechRun++;globalThis.speechSynthesis?.cancel();$('speechHighlight').textContent='Stopped.';}
function speak(text){stopSpeech();const run=speechRun;const synth=globalThis.speechSynthesis, voice=synth?.getVoices().find(v=>v.localService&&v.lang.toLowerCase().startsWith('ml'));if(!voice){$('speechHighlight').textContent='No on-device Malayalam voice installed. Audio was not sent to a service.';return;}
 const sentences=[...new Intl.Segmenter('ml',{granularity:'sentence'}).segment(text)].map(x=>x.segment.trim()).filter(Boolean);
 if(!sentences.length){$('speechHighlight').textContent='Enter text to read.';return;}
 function next(i){if(speechRun!==run)return;if(i===sentences.length){$('speechHighlight').textContent='Finished.';return;}const u=new SpeechSynthesisUtterance(sentences[i]);u.lang='ml-IN';u.voice=voice;u.rate=Number($('speechRate').value)*(document.body.classList.contains('elder')?.75:1);u.onstart=()=>{if(speechRun===run)$('speechHighlight').textContent=sentences[i];};u.onend=()=>next(i+1);u.onerror=e=>{if(speechRun===run)$('speechHighlight').textContent='Speech unavailable: '+e.error;};synth.speak(u);}next(0);
}
export function initTools({stage,latestChat}){
 window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEvent=e;$('installApp').disabled=false;});
 $('installApp').onclick=async()=>{if(!installEvent)return;await installEvent.prompt();installEvent=null;$('installApp').disabled=true;};
 $('probeDevice').onclick=probe;$('provider').addEventListener('change',updateModelCard);$('gpuModel').addEventListener('change',updateModelCard);updateModelCard();
 navigator.getBattery?.().then(b=>battery=b).catch(()=>{});
 window.addEventListener('error',()=>recordError('browser-error'));window.addEventListener('unhandledrejection',()=>recordError('unhandled-rejection'));
 $('exportDiagnostics').onclick=async()=>file('kerallm-diagnostics.json',JSON.stringify(diagnostics(await all('workspace')),null,2));
 $('clearDiagnostics').onclick=async()=>{for(const r of await all('workspace'))if(r.id.startsWith('diagnostic:'))await remove('workspace',r.id);await renderErrors();};renderErrors().catch(()=>{});
 $('normRun').onclick=()=>setOutput('normOutput',()=>{const r=normalizeMalayalam($('normInput').value,{digits:$('normDigits').checked});return r.text+(r.warnings.length?'\n\n'+r.warnings.join('\n'):'');});
 $('parseNumber').onclick=()=>setOutput('numberOutput',()=>JSON.stringify(parseAmount($('numberInput').value),null,2));
 $('parseDate').onclick=()=>setOutput('dateOutput',()=>JSON.stringify(parseDate($('dateInput').value),null,2));
 $('draftType').replaceChildren(...templates.map(t=>{const o=node('option',t.title);o.value=t.id;return o;}));
 $('draftForm').onsubmit=e=>{e.preventDefault();try{$('draftOutput').textContent=draftTemplate($('draftType').value,{recipient:$('draftRecipient').value,details:$('draftDetails').value,sender:$('draftSender').value});$('draftDownload').disabled=false;}catch(err){$('draftOutput').textContent=err.message;$('draftDownload').disabled=true;}};
 $('draftDownload').onclick=()=>{if(!$('draftDownload').disabled&&$('draftOutput').textContent)file('kerallm-draft.txt',$('draftOutput').textContent,'text/plain;charset=utf-8');};
 $('dictionaryQuery').oninput=()=>{$('dictionaryResults').replaceChildren(...lookup($('dictionaryQuery').value).map(w=>node('li',w.ml+' · '+w.roman+' · '+w.en+' — '+w.example)));if(!$('dictionaryResults').children.length)$('dictionaryResults').append(node('li','No matching word in the seed lexicon.'));};
 const word=dailyWord();$('dailyWord').textContent=word.ml+' · '+word.en+' — '+word.example;$('listenDaily').onclick=()=>speak(word.example);
 $('readText').onclick=()=>speak($('readInput').value);$('stopReading').onclick=stopSpeech;
 $('searchCircular').onclick=()=>{$('circularResults').replaceChildren(...extractSentences($('circularText').value,$('circularQuery').value).map(x=>node('li','Sentence '+x.number+': '+x.quote)));if(!$('circularResults').children.length)$('circularResults').append(node('li','No matching sentence. No conclusion drawn.'));};
 $('teachPrompt').onclick=()=>stage('Answer as a Malayalam teacher. Explain rule first, example second and common mistake third. Topic: '+$('registerInput').value);
 $('elderPrompt').onclick=()=>stage('Respond in formal, respectful Malayalam with minimal English loanwords; explain uncertainty clearly. Topic: '+$('registerInput').value);
 let last=null;$('transliterate').onclick=()=>{last=$('prompt').value;$('prompt').value=transliterateKnown(last);$('undoTransliterate').disabled=false;};$('undoTransliterate').onclick=()=>{if(last!==null){$('prompt').value=last;last=null;}$('undoTransliterate').disabled=true;};
 $('prompt').addEventListener('input',()=>{last=null;$('undoTransliterate').disabled=true;});
 $('shapingGrid').replaceChildren(...shapingCases.map(x=>node('span',x)));
 $('shapingFont').onchange=()=>{$('shapingGrid').style.fontFamily=$('shapingFont').value;};
 $('shareChatImage').onclick=async()=>{try{const text=latestChat();if(!text)throw Error('There is no completed chat to export.');await document.fonts.load('36px "Noto Sans Malayalam"',text);await document.fonts.ready;const c=document.createElement('canvas');c.width=1080;const ctx=c.getContext('2d');ctx.font='36px "Noto Sans Malayalam", sans-serif';const lines=[];for(const paragraph of text.split('\n')){let line='';for(const {segment} of new Intl.Segmenter('ml',{granularity:'grapheme'}).segment(paragraph)){if(ctx.measureText(line+segment).width>940&&line){lines.push(line);line='';}line+=segment;}lines.push(line);}if(lines.length>120)throw Error('Chat is too long for one card; export text instead.');c.height=180+lines.length*60;ctx.fillStyle='#fbf8f2';ctx.fillRect(0,0,c.width,c.height);ctx.fillStyle='#0d5c63';ctx.font='bold 42px "Noto Sans Malayalam", sans-serif';ctx.fillText('KeraLLM',68,76);ctx.font='36px "Noto Sans Malayalam", sans-serif';ctx.fillStyle='#14201e';lines.forEach((l,i)=>ctx.fillText(l,68,136+i*60));const blob=await new Promise(resolve=>c.toBlob(resolve,'image/png'));if(!blob)throw Error('PNG export failed.');const u=URL.createObjectURL(blob),a=node('a','');a.href=u;a.download='kerallm-chat.png';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);$('toolsStatus').textContent='PNG downloaded locally.';}catch(e){$('toolsStatus').textContent=e.message;}};
}
