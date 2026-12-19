import catalog from './master-data/prompt-library.json';
import datasetCatalog from './master-data/datasets-registry.json';
import bench from './master-data/kerabench.json';
import normRaw from './master-data/normalisation-pairs.jsonl?raw';
import romanRaw from './master-data/manglish-pairs.jsonl?raw';
import {uniqueTemplates,fillPrompt,parseSeedLines,runSeedChecks,nextRecents} from './master-resources.mjs';
import {get,put} from './storage.js';
const $=id=>document.getElementById(id);
const el=(tag,text='')=>{const n=document.createElement(tag);n.textContent=text;return n;};
const norm=parseSeedLines(normRaw),roman=parseSeedLines(romanRaw),templates=uniqueTemplates(catalog);
export function resetMasterResources(){
 $('masterRecents').replaceChildren();$('masterRecentEmpty').hidden=false;$('masterPromptForm').reset();$('masterPromptPreview').textContent='';$('masterPromptStatus').textContent='';$('masterStagePrompt').disabled=true;
}
export function initMasterResources(stage){
 const select=$('masterPromptSelect');
 select.replaceChildren(...templates.map(t=>{const option=el('option',t.title_ml+' · '+t.category);option.value=t.id;return option;}));
 const current=()=>templates.find(t=>t.id===select.value);
 const labels={name:'Name / പേര്',place:'Place / സ്ഥലം',date:'Date / തീയതി',reason:'Reason / കാരണം'};
 function renderFields(){
  $('masterPromptFields').replaceChildren(...current().inputs.map(key=>{
   const label=el('label',labels[key]||key),input=el('input');input.name=key;input.maxLength=1000;input.required=true;input.autocomplete='off';label.append(input);return label;
  }));
  $('masterPromptPreview').textContent='';$('masterStagePrompt').disabled=true;$('masterPromptStatus').textContent='';
 }
 function fill(){return fillPrompt(current(),Object.fromEntries(new FormData($('masterPromptForm'))));}
 $('masterPromptCount').textContent=catalog.count+' supplied records · '+templates.length+' distinct prompt texts. All seed templates require native review; no official forms.';
 select.onchange=renderFields;renderFields();
 $('masterPromptForm').addEventListener('input',()=>{$('masterStagePrompt').disabled=true;$('masterPromptPreview').textContent='';});
 $('masterPromptForm').onsubmit=e=>{e.preventDefault();try{$('masterPromptPreview').textContent=fill();$('masterStagePrompt').disabled=false;$('masterPromptStatus').textContent='Prepared locally. Review before using a model.';}catch(err){$('masterPromptStatus').textContent=err.message;}};
 async function renderRecents(){
  const list=(await get('workspace','master-recent-templates'))?.ids||[];
  $('masterRecents').replaceChildren(...list.filter(id=>templates.some(t=>t.id===id)).map(id=>{
   const template=templates.find(t=>t.id===id),btn=el('button',template.title_ml);btn.type='button';btn.onclick=()=>{select.value=id;renderFields();$('masterPromptForm').scrollIntoView();};return btn;
  }));
  $('masterRecentEmpty').hidden=!!$('masterRecents').children.length;
 }
 renderRecents().catch(()=>{});
 $('masterStagePrompt').onclick=async()=>{try{
  const text=fill();if(!stage(text)){ $('masterPromptStatus').textContent='Wait for the current generation to finish.';return;}
  const old=(await get('workspace','master-recent-templates'))?.ids||[];
  await put('workspace',{id:'master-recent-templates',ids:nextRecents(old,current().id)});await renderRecents();
 }catch(err){$('masterPromptStatus').textContent=err.message;}};
 $('masterClearRecents').onclick=async()=>{try{await put('workspace',{id:'master-recent-templates',ids:[]});await renderRecents();}catch(err){$('masterPromptStatus').textContent=err.message;}};
 $('masterDatasetList').replaceChildren(...datasetCatalog.datasets.map(d=>{
  const card=el('article'),title=el('h3',d.name),description=el('p',d.type+' · '+(d.seed_file?'Uploaded seed file, unreviewed':'Proposed only, not acquired'));
  card.className='module-card';card.append(title,description);return card;
 }));
 $('masterSeedCounts').textContent=norm.length+' synthetic normalization fixtures · '+roman.length+' unreviewed Manglish seed pairs. Neither is admitted to training.';
 $('masterNormPreview').textContent=JSON.stringify(norm.slice(0,3),null,2);$('masterManglishPreview').textContent=JSON.stringify(roman,null,2);
 $('masterBenchTargets').textContent='Proposed suites: '+bench.suites.join(', ')+'. '+bench.rule;
 $('masterRunSeedChecks').onclick=()=>{
  const report=runSeedChecks(norm,roman);
  $('masterSeedResult').textContent=report.normalisation.matches+'/'+report.normalisation.total+' normalization exact matches · '+report.manglish.matches+'/'+report.manglish.total+' Manglish exact matches. '+report.scope;
  $('masterSeedDetails').replaceChildren(...[...report.normalisation.rows.map(r=>({...r,kind:'Normalization'})),...report.manglish.rows.map(r=>({...r,kind:'Manglish'}))].map(row=>{
   const tr=el('tr');for(const val of [row.kind+' '+row.id,row.source,row.expected,row.actual,row.match?'Exact match':'Mismatch',row.warning||''])tr.append(el('td',val));return tr;
  }));
 };
}
