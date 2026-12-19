import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {districtIndex,findDistricts,districtPrompt} from '../studio/district-tools.mjs';
const data=JSON.parse(readFileSync(new URL('../studio/master-data/gazetteer-kerala.json',import.meta.url),'utf8'));
test('all district/topic combinations are valid and searchable in English and Malayalam',()=>{
 const i=districtIndex(data);assert.equal(i.length,14);assert.equal(i.flatMap(d=>d.topics).length,336);
 assert.equal(findDistricts(i,'എറണാകുളം')[0].en,'Ernakulam');assert.equal(findDistricts(i,'erna').length,1);
 assert.match(districtPrompt(i,'ernakulam','education'),/എറണാകുളം · വിദ്യാഭ്യാസം/);
 assert.throws(()=>districtPrompt(i,'other','education'));assert.throws(()=>districtIndex({districts:[]}));
});
test('archive audit distinguishes synthetic rows from native quality',()=>{
 const a=JSON.parse(readFileSync(new URL('../studio/master-data/pack-audit.json',import.meta.url),'utf8'));
 assert.equal(a.files,486);assert.equal(a.seo_pages,336);assert.equal(a.images,84);
 const entries=Object.values(a.synthetic);assert.equal(entries.reduce((n,e)=>n+e.rows,0),38000);assert.equal(entries[1].unique_prompts,4012);
 assert.ok(entries.every(e=>e.status.includes('excluded_from_training')));
});
