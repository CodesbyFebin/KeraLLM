import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {uniqueTemplates,fillPrompt,parseSeedLines,runSeedChecks,nextRecents} from '../studio/master-resources.mjs';
const read=n=>readFileSync(new URL('../studio/master-data/'+n,import.meta.url),'utf8');
test('uploaded source has 72 records but exactly 12 distinct usable prompts',()=>{
 const all=JSON.parse(read('prompt-library.json')),unique=uniqueTemplates(all);
 assert.equal(all.templates.length,72);assert.equal(unique.length,12);
 const text=fillPrompt(unique[0],{name:'<script>{place}</script>',place:'കൊച്ചി',date:'2026-12-19',reason:'പഠനം'});
 assert(text.includes('<script>{place}</script>'));assert(text.includes('കൊച്ചി'));assert(text.includes('പഠനം'));
 assert.throws(()=>fillPrompt(unique[0],{name:'',place:'x',date:'x',reason:'x'}));
 assert.throws(()=>uniqueTemplates({...all,count:99}));
 assert.deepEqual(nextRecents(['a','b','c'],'b'),['b','a','c']);
});
test('seed checks run actual conservative normalizer and known-word transliterator, not a fake score',()=>{
 const normal=parseSeedLines(read('normalisation-pairs.jsonl')),roman=parseSeedLines(read('manglish-pairs.jsonl'));
 const r=runSeedChecks(normal,roman);
 assert.equal(r.normalisation.total,36);assert.equal(r.manglish.total,6);
 assert.equal(r.normalisation.matches,0);assert.equal(r.manglish.matches,0);
 assert(r.normalisation.rows.every(x=>x.actual.includes('\u200c')&&x.warning.includes('preserved')));
 assert.equal(r.manglish.rows[0].actual,'njan naale veetil pokum');
 assert(r.scope.includes('Not model inference'));
});
