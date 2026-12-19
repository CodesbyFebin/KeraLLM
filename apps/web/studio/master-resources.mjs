/** Validated imported seed resources; never automatic training or model claims. */
import {normalizeMalayalam,transliterateKnown} from './language-tools.mjs';

export function uniqueTemplates(library){
 const ids=new Set(),seen=new Set(),out=[];
 if(!Array.isArray(library?.templates)||library.count!==library.templates.length)throw Error('Invalid prompt library count');
 for(const item of library.templates){
  if(typeof item.id!=='string'||ids.has(item.id)||typeof item.prompt_ml!=='string'||!item.prompt_ml||!Array.isArray(item.inputs)||item.status!=='seed_template_needs_native_review')throw Error('Invalid prompt seed');
  ids.add(item.id);
  const fields=[...item.prompt_ml.matchAll(/\{([a-z_]+)\}/g)].map(x=>x[1]);
  if(new Set(item.inputs).size!==item.inputs.length||new Set(fields).size!==item.inputs.length||fields.some(x=>!item.inputs.includes(x)))throw Error('Invalid prompt placeholders');
  if(!seen.has(item.prompt_ml)){seen.add(item.prompt_ml);out.push(item);}
 }
 return out;
}
export function fillPrompt(template,values){
 if(!template||!Array.isArray(template.inputs)||!values||typeof values!=='object')throw Error('Select a template');
 for(const key of template.inputs){
  if(typeof values[key]!=='string'||!values[key].trim()||values[key].length>1000)throw Error('Complete every field (1–1,000 characters).');
 }
 return template.prompt_ml.replace(/\{([a-z_]+)\}/g,(_,key)=>values[key].trim());
}
export function parseSeedLines(raw){return raw.split(/\r?\n/).filter(l=>l.trim()).map(l=>JSON.parse(l));}
export function runSeedChecks(normalisation,manglish){
 const normalize=normalisation.map((row,index)=>{
  if(row.status!=='synthetic_seed'||typeof row.dirty!=='string'||typeof row.clean!=='string')throw Error('Unexpected normalisation seed');
  const actual=normalizeMalayalam(row.dirty).text;
  return {id:index+1,source:row.dirty,expected:row.clean,actual,match:actual===row.clean,warning:normalizeMalayalam(row.dirty).warnings.join(' ')};
 });
 const roman=manglish.map((row,index)=>{
  if(row.status!=='seed_needs_native_review'||typeof row.manglish!=='string'||typeof row.malayalam!=='string')throw Error('Unexpected Manglish seed');
  const actual=transliterateKnown(row.manglish);
  return {id:index+1,source:row.manglish,expected:row.malayalam,actual,match:actual===row.malayalam};
 });
 return {normalisation:{total:normalize.length,matches:normalize.filter(r=>r.match).length,rows:normalize},manglish:{total:roman.length,matches:roman.filter(r=>r.match).length,rows:roman},scope:'Exact comparison against uploaded unreviewed seed text. Not model inference, native validation or benchmark quality.'};
}
export function nextRecents(list,id,max=6){
 return [id,...(Array.isArray(list)?list.filter(x=>typeof x==='string'&&x!==id):[])].slice(0,max);
}
