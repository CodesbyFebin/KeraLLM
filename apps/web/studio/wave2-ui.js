import {all,get,put,remove,putMany} from './storage.js';
import {donationDraft,donationMode,notebookRecord,importNotes,searchNotes,textStats,words,sha256File,numberWordExpression,parseWordExpression,structureStats} from './wave2-core.mjs';
import {normalizeMalayalam,lookup} from './language-tools.mjs';
import {proverbs,emergency,tapLetters} from './wave2-data.mjs';
import {speakLocal} from './ecosystem.js';
const $=id=>document.getElementById(id);
const node=(tag,text='')=>{const n=document.createElement(tag);n.textContent=text;return n;};
const button=(title,fn)=>{const b=node('button',title);b.type='button';b.onclick=fn;return b;};
function download(name,data){const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=node('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
const notes=async()=> (await all('workspace')).filter(r=>r.id.startsWith('note:')).sort((a,b)=>b.createdAt.localeCompare(a.createdAt));
const corrections=async()=> (await all('workspace')).filter(r=>r.id.startsWith('correction:'));
let mode='never',pendingTap='';
const pending='donation:pending';
async function refreshDonation(){const r=await get('workspace',pending);$('donationStatus').textContent=r&&mode===r.mode?'One '+r.mode+' draft staged locally; not uploaded.':'No donation draft staged.';$('exportDonation').disabled=!(r&&mode===r.mode&&mode!=='never');}
async function changeMode(value){mode=donationMode(value);$('donationSelect').value=mode;await remove('workspace',pending);await refreshDonation();}
export async function renderNotes(){const result=searchNotes(await notes(),$('noteSearch').value),box=$('noteList');box.replaceChildren();for(const n of result){const card=node('article');card.className='module-card';card.append(node('h3',n.title),node('p',n.body),node('small',n.createdAt),node('p',n.question?'Source question: '+n.question:''),button('Delete note',async()=>{await remove('workspace',n.id);await renderNotes();}));box.append(card);}$('noteStatus').textContent=result.length+' matching local notes';}
export async function saveNote({title,body,question=''}){await put('workspace',notebookRecord({title,body,question},crypto.randomUUID(),new Date().toISOString()));await renderNotes();}
export async function resetWave2(){await changeMode('never');await renderNotes();$('noteTitle').value='';$('noteBody').value='';$('noteSearch').value='';$('letterPreview').textContent='';pendingTap='';}
function textOutput(id,fn){try{$(id).textContent=fn();}catch(e){$(id).textContent=e.message;}}
export function initWave2({currentChat,stage}){
 changeMode('never').catch(()=>{$('donationStatus').textContent='Local storage unavailable.';});
 $('donationSelect').onchange=()=>changeMode($('donationSelect').value).catch(e=>$('donationStatus').textContent=e.message);
 $('stageDonation').onclick=async()=>{try{const selected=mode;if(selected==='never')throw Error('Donation is off.');if(!confirm('Create a local export draft only? Remove private information before sharing. No training permission is granted.'))return;const record=donationDraft(selected,{chat:currentChat(),corrections:await corrections()},'pending',new Date().toISOString());if(mode!==selected)return;await put('workspace',record);if(mode!==selected)await remove('workspace',pending);await refreshDonation();}catch(e){$('donationStatus').textContent=e.message;}};
 $('exportDonation').onclick=async()=>{const r=await get('workspace',pending);if(!r||r.mode!==mode||mode==='never')return;if(confirm('Download only the staged '+r.mode+' payload? Exported copies cannot be recalled. Nothing is sent by KeraLLM.'))download('kerallm-donation-draft.json',r);};
 $('noteForm').onsubmit=async e=>{e.preventDefault();try{await saveNote({title:$('noteTitle').value,body:$('noteBody').value});$('noteForm').reset();}catch(err){$('noteStatus').textContent=err.message;}};
 $('noteSearch').oninput=()=>renderNotes().catch(e=>$('noteStatus').textContent=e.message);
 $('exportNotes').onclick=async()=>download('kerallm-notebook.json',{version:1,notes:await notes()});
 $('importNotes').onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>5*1024*1024)throw Error('Notebook import limit 5 MiB.');const records=importNotes(JSON.parse(await f.text()),()=>crypto.randomUUID());await putMany('workspace',records);await renderNotes();$('noteStatus').textContent=records.length+' notes imported; existing notes kept.';}catch(err){$('noteStatus').textContent=err.message;}finally{e.target.value='';}};
 renderNotes().catch(e=>$('noteStatus').textContent=e.message);
 $('analyzeText').onclick=()=>{try{const text=$('analysisInput').value;if(text.length>50000)throw Error('Limit: 50,000 characters.');const stats=textStats(text),top=stats.frequency.slice(0,10),set=new Set(top.map(x=>x.word));$('analysisStats').textContent=stats.words+' words · '+stats.sentences+' sentences · '+stats.minutes.toFixed(2)+' min at assumed 120 words/min · '+stats.meanWordsPerSentence.toFixed(1)+' words/sentence. Not a validated grade score.';
 const box=$('wordHeatmap');box.replaceChildren(...words(text).map(p=>p.isWordLike&&set.has(normalizeMalayalam(p.segment).text.toLowerCase())?node('mark',p.segment):document.createTextNode(p.segment)));
 $('frequencyList').replaceChildren(...top.map(x=>{const b=button(x.word+' · '+x.count,()=>{const result=lookup(x.word);$('frequencyMeaning').textContent=result.length?result.map(w=>w.ml+' — '+w.en+' · '+w.example).join('\n'):'Not found in seed dictionary.';});return b;}));}catch(e){$('analysisStats').textContent=e.message;}};
 $('numberWordsRun').onclick=()=>textOutput('numberWordsResult',()=>{const value=numberWordExpression($('numberWordsInput').value);return value+'\nRound-trip digits: '+parseWordExpression(value);});
 $('verifyArtifact').onclick=async()=>{const f=$('artifactFile').files[0];if(!f)return $('integrityResult').textContent='Select a local artifact.';$('verifyArtifact').disabled=true;try{const r=await sha256File(f,$('expectedHash').value);$('integrityResult').textContent=r.file+' · '+(r.matches?'Matches supplied digest.':'DIGEST MISMATCH — do not load this file.')+'\n'+r.digest;}catch(e){$('integrityResult').textContent=e.message;}finally{$('verifyArtifact').disabled=false;}};
 $('coachRun').onclick=()=>textOutput('coachResult',()=>{const x=structureStats($('coachText').value);return x.words+' words · '+x.paragraphs+' paragraphs · '+x.bulletLines+' bullet/numbered lines. Review whether an introduction, supporting points and conclusion suit the question. This is a format check, not teacher feedback or a grade.';});
 $('repeatAnswer').onclick=()=>{const m=currentChat().messages.filter(x=>x.role==='assistant'&&x.content&&!x.failed&&!x.superseded).at(-1);if(m)speakLocal(m.content,x=>$('elderStatus').textContent=x);else $('elderStatus').textContent='No completed answer.';};
 $('tapLetters').replaceChildren(...tapLetters.map(l=>button(l,()=>{if(pendingTap===l){$('prompt').value+=l;pendingTap='';$('letterPreview').textContent='Added '+l;}else{pendingTap=l;$('letterPreview').textContent='Tap '+l+' again to confirm.';}})));
 $('tapSpace').onclick=()=>{$('prompt').value+=' ';pendingTap='';$('letterPreview').textContent='Space added.';};
 $('tapUndo').onclick=()=>{const parts=[...new Intl.Segmenter('ml',{granularity:'grapheme'}).segment($('prompt').value)];parts.pop();$('prompt').value=parts.map(p=>p.segment).join('');pendingTap='';$('letterPreview').textContent='Last grapheme removed.';};
 $('tapToChat').onclick=()=>stage($('prompt').value);
 $('proverbList').replaceChildren(...proverbs.map(([ml,en,near])=>{const row=node('article');row.className='module-card';row.append(node('h3',ml),node('p',en),node('p','Approximate English parallel: '+near));return row;}));
 $('emergencyAsOf').textContent='Directory checked '+emergency.asOf+'; cached contacts only. Not live alerts, shelter availability or a substitute for emergency services.';
 $('emergencyContacts').replaceChildren(...emergency.numbers.map(([label,number])=>{const p=node('p'),a=node('a',number);a.href='tel:'+number;p.append(document.createTextNode(label+' · '),a);return p;}));
 $('emergencyGuidance').replaceChildren(...emergency.guidanceMl.map((line,i)=>node('li',line+' — '+emergency.guidanceEn[i])));
 for(const [id,url] of [['emergencyDirectory',emergency.directory],['emergencyGuide',emergency.guidance],['emergencyGuide2',emergency.guidance2]])$(id).href=url;
}
