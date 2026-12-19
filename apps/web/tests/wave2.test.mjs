import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {freshness,generationCap,chargeBudget,donationDraft,notebookRecord,importNotes,searchNotes,textStats,sha256File,numberWordExpression,parseWordExpression,structureStats} from '../studio/wave2-core.mjs';
test('unknown freshness never implies verified fact; dated source thresholds',()=>{
 const now=Date.parse('2026-12-19T12:00:00Z');
 assert.equal(freshness({generatedAt:'2026-12-19',now}).status,'unknown');
 assert.equal(freshness({sourceDates:['2026-11-18'],now}).status,'stale');
 assert.equal(freshness({sourceDates:['2026-12-01'],now}).status,'dated');
 assert.equal(freshness({sourceDates:['2026-12-01','not a date'],now}).status,'unknown');
 assert.equal(freshness({sourceDates:['2027-01-01'],now}).status,'unknown');
});
test('presets clamp to session remainder and low-memory limit; unknown usage reserves cap',()=>{
 assert.equal(generationCap('short'),32);assert.equal(generationCap('balanced'),128);assert.equal(generationCap('detailed'),256);assert.equal(generationCap('detailed',12),12);assert.equal(generationCap('detailed',999,true),64);assert.equal(generationCap('short',0),0);assert.throws(()=>generationCap('unknown'));assert.equal(chargeBudget(32,32,null),0);assert.equal(chargeBudget(100,32,14),86);
});
test('donation payload is strictly scoped, no implicit training rights or private metadata',()=>{
 const input={chat:{messages:[{role:'user',content:'നമസ്കാരം',token:'secret'},{role:'assistant',content:'old',superseded:true},{role:'assistant',content:'failed',failed:true}]},corrections:[{id:'correction:1',source:'learn',original:'a',corrected:'അ',review_status:'unreviewed',created_at:'2026-12-19T00:00:00Z',consent:{version:'local-correction-v1',scope:'local draft',self_attested_adult_and_rights:true}}]};
 const now='2026-12-19T00:00:00Z';
 assert.throws(()=>donationDraft('never',input,'pending',now));
 const chat=donationDraft('chat',input,'pending',now);assert.deepEqual(chat.payload,{messages:[{role:'user',content:'നമസ്കാരം'}]});assert.equal(chat.training_eligible,false);
 const correction=donationDraft('corrections',input,'pending',now);assert.deepEqual(correction.payload,{corrections:[{source:'learn',original:'a',corrected:'അ',created_at:'2026-12-19T00:00:00Z',consent:{version:'local-correction-v1',scope:'local draft',self_attested_adult_and_rights:true}}]});
});
test('notebook preserves title, body, question and date through JSON; import is validated',()=>{
 const note=notebookRecord({title:'കുറിപ്പ്',body:'കൂട്ടക്ഷരം',question:'എന്ത്?'},'one','2026-12-19T00:00:00.000Z');
 const [restored]=importNotes(JSON.parse(JSON.stringify({version:1,notes:[note]})),()=>'two');
 assert.equal(restored.id,'note:two');assert.deepEqual({...restored,id:note.id},note);assert.equal(searchNotes([note],'കൂട്ടക്ഷരം').length,1);assert.equal(searchNotes([note],'missing').length,0);assert.throws(()=>importNotes({version:1,notes:[{title:'only'}]},()=>'x'));
});
test('frequency on exactly 1,000 authored word occurrences and reading estimate',()=>{
 const text=('മലയാളം വെള്ളം ').repeat(500);const x=textStats(text);assert.equal(x.words,1000);assert.equal(x.frequency.length,2);assert.ok(x.frequency.every(w=>w.count===500));assert.equal(x.minutes,1000/120);
 assert.equal(structureStats('One\n\n- Two\n- Three').paragraphs,2);assert.equal(structureStats('One\n\n- Two\n- Three').bulletLines,2);
});
test('500 deterministic integer place-value expressions round-trip, not natural cheque text',()=>{
 const cases=[0,1,10,100,147500,100000000];for(let i=0;i<494;i++)cases.push((i*203451+17)%100000001);assert.equal(cases.length,500);for(const number of cases)assert.equal(parseWordExpression(numberWordExpression(String(number))),number);
 assert.equal(numberWordExpression('൧,൪൭,൫൦൦'),numberWordExpression('147500'));assert.throws(()=>numberWordExpression('100000001'));assert.throws(()=>numberWordExpression('1,2,3'));
});
test('actual SHA-256 digest matches exact bytes; changed file fails',async()=>{
 const known='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad';
 const a=new File(['abc'],'a.bin'),b=new File(['abd'],'a.bin');
 assert.equal((await sha256File(a,known)).matches,true);assert.equal((await sha256File(b,known)).matches,false);await assert.rejects(sha256File(a,'bad'));
});
test('Wave 2 catalog contains all original numbered proof criteria and defensible statuses',()=>{
 const r=JSON.parse(readFileSync(new URL('../../../docs/roadmap/wave2.json',import.meta.url),'utf8'));assert.deepEqual(r.requirements.map(x=>x.id),Array.from({length:50},(_,i)=>i+51));assert.equal(r.requirements.filter(x=>x.size==='S').length,21);assert.equal(r.requirements.filter(x=>x.size==='M').length,22);assert.equal(r.requirements.filter(x=>x.size==='L').length,7);assert.ok(r.requirements.every(x=>x.requirement&&x.acceptance&&x.remaining&&Object.hasOwn(r.status_meanings,x.status)));
});
