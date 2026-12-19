import gazetteer from './master-data/gazetteer-kerala.json';
import audit from './master-data/pack-audit.json';
import {districtIndex,findDistricts,districtPrompt} from './district-tools.mjs';
const $=id=>document.getElementById(id);
const option=(value,text)=>{const o=document.createElement('option');o.value=value;o.textContent=text;return o;};
const index=districtIndex(gazetteer);
export function initDistrictExplorer(stage){
 const search=$('districtSearch'),district=$('districtSelect'),topic=$('districtTopic'),preview=$('districtPreview'),button=$('districtStage'),status=$('districtStatus');
 function updatePreview(){
  if(!district.value||!topic.value){preview.textContent='';button.disabled=true;return;}
  preview.textContent=districtPrompt(index,district.value,topic.value);button.disabled=false;
 }
 function updateTopics(){
  const d=index.find(r=>r.id===district.value);
  topic.replaceChildren(...(d?.topics||[]).map(t=>option(t.id,t.ml+' · '+t.en)));updatePreview();
 }
 function updateDistricts(){
  const options=findDistricts(index,search.value),old=district.value;
  district.replaceChildren(...options.map(d=>option(d.id,d.ml+' · '+d.en)));
  if(options.some(d=>d.id===old))district.value=old;
  $('districtCount').textContent=options.length+' of '+index.length+' districts · '+audit.gazetteer_topics+' topics each';
  updateTopics();status.textContent=options.length?'':'No districts match your search.';
 }
 search.oninput=updateDistricts;district.onchange=updateTopics;topic.onchange=updatePreview;
 button.onclick=()=>{if(stage(districtPrompt(index,district.value,topic.value)))status.textContent='Prompt staged. Review it before sending.';else status.textContent='Wait until generation finishes.';};
 updateDistricts();
 $('packAudit').textContent=Object.values(audit.synthetic).map(x=>x.rows.toLocaleString('en-US')+' records / '+x.unique_prompts.toLocaleString('en-US')+' distinct prompts').join(' · ')+'. Synthetic/unreviewed; excluded from training and quality claims. '+audit.handwritten_cases+' candidate gate cases; no live evaluation score.';
}
