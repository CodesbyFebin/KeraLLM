import entries from './lexicon-seed.json';
import {get,put} from './storage.js';
const $=id=>document.getElementById(id),key='lexicon-practice';let learned=new Set(),filtered=entries,cursor=0,revealed=false,speech;
const status=()=>{$('lexProgress').textContent=learned.size+' / '+entries.length+' marked familiar (self-reported) · '+filtered.length+' matching cards';};
function render(){
 const card=filtered[cursor];status();
 $('lexWord').textContent=card?card.malayalam:'No matching cards';$('lexMeaning').textContent=card&&revealed?card.manglish+' · '+card.english:'';
 $('lexReveal').disabled=!card;$('lexListen').disabled=!card;$('lexDone').disabled=!card;$('lexNext').disabled=filtered.length<2;
 $('lexReveal').textContent=revealed?'Hide meaning':'Reveal meaning';
 $('lexDone').textContent=card&&learned.has(card.id)?'Mark for practice':'Mark familiar';
}
export function resetLexicon(){learned=new Set();filtered=entries;cursor=0;revealed=false;$('lexSearch').value='';render();}
export async function initLexicon(speak){
 speech=speak;const known=(await get('workspace',key))?.known||[];learned=new Set(known.filter(x=>entries.some(e=>e.id===x)));render();
 $('lexSearch').oninput=()=>{const q=$('lexSearch').value.normalize('NFC').trim().toLowerCase();filtered=entries.filter(e=>[e.malayalam,e.manglish,e.english].some(v=>v.normalize('NFC').toLowerCase().includes(q)));cursor=0;revealed=false;render();};
 $('lexReveal').onclick=()=>{revealed=!revealed;render();};$('lexListen').onclick=()=>{if(filtered[cursor])speech(filtered[cursor].malayalam);};
 $('lexNext').onclick=()=>{cursor=(cursor+1)%filtered.length;revealed=false;render();};
 $('lexDone').onclick=async()=>{const card=filtered[cursor];if(!card)return;const next=new Set(learned);if(next.has(card.id))next.delete(card.id);else next.add(card.id);$('lexDone').disabled=true;try{await put('workspace',{id:key,known:[...next]});learned=next;render();}catch(e){$('lexProgress').textContent='Storage failed: '+e.message;$('lexDone').disabled=false;}};
}
