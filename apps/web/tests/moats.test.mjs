import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const catalog=JSON.parse(readFileSync(new URL('../../../docs/roadmap/moats.json', import.meta.url),'utf8'));
test('roadmap contains all fifty uniquely numbered gated features, ten per moat',()=>{
  assert.equal(catalog.schema_version,1);
  assert.deepEqual(catalog.features.map(f=>f.id), Array.from({length:50},(_,i)=>i+1));
  const groups=['data','language','distribution','creator','platform'];
  for(const group of groups)assert.equal(catalog.features.filter(f=>f.group===group).length,10);
  assert.equal(new Set(catalog.features.map(f=>f.name)).size,50);
  for(const f of catalog.features){
    assert.ok(groups.includes(f.group));
    assert.ok(Object.hasOwn(catalog.status_meaning,f.status));
    assert.ok(f.owner&&f.scope&&f.release_gate);
  }
  for(const id of [8,9,25,40])assert.equal(catalog.features.find(f=>f.id===id).status,'safeguard-gated');
});
