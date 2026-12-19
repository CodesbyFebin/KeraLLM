import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=name=>JSON.parse(readFileSync(new URL('../../../docs/roadmap/'+name,import.meta.url),'utf8'));
test('100 uploaded feature IDs retain distinct namespace and release gates',()=>{
 const r=read('feature-registry.json');
 assert.equal(r.features.length,100);
 assert.deepEqual(r.features.map(f=>f.id),Array.from({length:100},(_,i)=>i+1));
 for(const f of r.features){
  assert.equal(f.namespace,f.id<=50?'moat':'execution');
  assert(['partial','planned','infra','partner','safeguard'].includes(f.audit.status));
  assert(f.audit.evidence&&f.audit.remaining&&f.title&&f.desc);
 }
 const wave=read('wave2.json');
 assert.equal(wave.requirements.length,50);
 assert.notEqual(r.features[50].title,wave.requirements[0].title);
 assert.equal(r.features[41].audit.status,'partial');
 const p=read('moat-proposals.json');assert.equal(p.items.length,50);
 for(const proposed of p.items)assert.deepEqual(r.features[proposed.id-1].proposal,proposed);
});
