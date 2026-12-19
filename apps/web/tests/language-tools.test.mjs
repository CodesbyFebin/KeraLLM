import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {normalizeMalayalam,parseAmount,parseDate,lookup,transliterateKnown,utf8Limit,shapingCases,extractSentences,dailyWord} from '../studio/language-tools.mjs';
import {templates,draftTemplate} from '../studio/drafts.mjs';
import {recommend,modelIds} from '../studio/model-guidance.mjs';
import {diagnostic,diagnostics,usageRow} from '../studio/local-observability.mjs';
test('legacy chillu variants fold; intentional joiners and emoji are preserved',()=>{
 for(const [legacy,canonical] of [['ണ്','ൺ'],['ന്','ൻ'],['ര്','ർ'],['ല്','ൽ'],['ള്','ൾ'],['ക്','ൿ']])assert.equal(normalizeMalayalam(legacy+'\u200d').text,canonical);
 assert.equal(normalizeMalayalam('ക്\u200cക 👩‍💻 ൨',{digits:true}).text,'ക്\u200cക 👩‍💻 2');
 assert.equal(normalizeMalayalam('ക്ക്').text,'ക്ക്');assert.equal(normalizeMalayalam('ക്\u200cക').warnings.length,1);
});
test('strict date and exact INR amounts round trip canonical values',()=>{
 for(const input of ['₹൨.൫ ലക്ഷം','250000','2,50,000.00']){const p=parseAmount(input);assert.equal(p.paise,'25000000');assert.equal(parseAmount(p.malayalam).paise,p.paise);}
 assert.equal(parseAmount('1.25 കോടി').paise,'1250000000');
 assert.throws(()=>parseAmount('1,2,3'));assert.throws(()=>parseAmount('1.234'));
 for(const input of ['29/02/2024','൨൯ ഫെബ്രുവരി ൨൦൨൪']){const d=parseDate(input);assert.equal(d.iso,'2024-02-29');assert.equal(parseDate(d.malayalam).iso,d.iso);}
 assert.throws(()=>parseDate('29/02/2023'));assert.throws(()=>parseDate('31/04/2026'));
});
test('all sixty drafts use the three supplied inputs; unknown and empty input rejected',()=>{
 assert.equal(templates.length,60);assert.equal(new Set(templates.map(t=>t.title)).size,60);
 for(const t of templates){const draft=draftTemplate(t.id,{recipient:'A',details:'വിവരം',sender:'B'});assert.ok(draft.includes(t.title)&&draft.includes('A')&&draft.includes('വിവരം')&&draft.includes('B'));}
 assert.throws(()=>draftTemplate(0,{recipient:'A',details:'x',sender:'B'}));assert.throws(()=>draftTemplate(1,{recipient:'',details:'x',sender:'B'}));
});
test('local lexicon and explicit transliteration preserve unknown English',()=>{
 assert.equal(lookup('water')[0].ml,'വെള്ളം');assert.equal(lookup('വെള്ളം')[0].en,'water');assert.equal(lookup('invalidword').length,0);
 assert.equal(transliterateKnown('namaskaram, hello project!'),'നമസ്കാരം, hello project!');
 assert.equal(dailyWord(new Date(2026,11,19)).ml,dailyWord(new Date(2026,11,19)).ml);
});
test('source sentence finder returns exact text not claims; compact cap respects graphemes',()=>{
 const source='പദ്ധതി ആരംഭിച്ചു. Deadline 20 December.';assert.deepEqual(extractSentences(source,'Deadline'),[{number:2,quote:'Deadline 20 December.'}]);assert.equal(extractSentences(source,'unknown').length,0);
 const r=utf8Limit('ക്ക'.repeat(1000));assert.ok(r.bytes<=2048&&r.truncated);assert.ok(/^ക്ക+$/u.test(r.text)||r.text==='ക്ക'.repeat(Math.floor(2048/9)));assert.equal(new TextEncoder().encode(r.text).length,r.bytes);
 assert.equal(shapingCases.length,200);assert.equal(new Set(shapingCases).size,200);
});
test('device recommendations are conservative and logs contain no private text',()=>{
 assert.equal(recommend({adapter:false,ram:16}).provider,'transformers');
 assert.equal(recommend({adapter:true,shaderF16:true,ram:4}).model,modelIds[0]);
 assert.equal(recommend({adapter:true,shaderF16:true,ram:8}).model,modelIds[1]);
 assert.equal(recommend({adapter:true,shaderF16:true,ram:16}).model,modelIds[2]);
 const r=diagnostic('generation-failed');assert.deepEqual(Object.keys(diagnostics([r])[0]),['code','at']);assert.throws(()=>diagnostic('secret'));
 assert.deepEqual(usageRow({provider:'webllm',elapsedMs:12.2,output:'ക'}),{provider:'webllm',elapsedMs:12,tokens:null,outputBytes:3,batteryDeltaPercentagePoints:null});
});
test('all fifty uploaded requirements preserve explicit acceptance gates',()=>{
 const audit=JSON.parse(readFileSync(new URL('../../../docs/roadmap/product-upgrade.json',import.meta.url),'utf8'));
 assert.deepEqual(audit.requirements.map(r=>r.id),Array.from({length:50},(_,i)=>i+1));
 assert.ok(audit.requirements.every(r=>r.requirement&&r.acceptance&&r.remaining&&Object.hasOwn(audit.status_meanings,r.status)));
});
