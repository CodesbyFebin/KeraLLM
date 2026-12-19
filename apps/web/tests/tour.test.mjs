import {test} from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import {steps,stepIndex,speeds} from '../studio/public/tour/steps.mjs';
const studio=readFileSync(new URL('../studio/index.html',import.meta.url),'utf8');
test('tour steps are unique, local and resolve to real module destinations',()=>{
 assert.equal(steps.length,15);
 assert.equal(new Set(steps.map(s=>s.title)).size,15);
 for(const step of steps){
  const url=new URL(step.href,'https://kerallm.invalid');
  assert.equal(url.origin,'https://kerallm.invalid');
  assert.ok(existsSync(new URL('../studio/public/brand/icons/'+step.icon+'.svg',import.meta.url)));
  if(url.pathname==='/studio/index.html'&&url.hash!=='#chat')assert.ok(studio.includes('data-page="'+url.hash.slice(1)+'"'),step.href);
  if(url.pathname==='/lab')assert.ok(['#datasets','#competitions'].includes(url.hash));
  if(url.pathname==='/studio/learn/index.html')assert.ok(existsSync(new URL('../studio/public/learn/index.html',import.meta.url)));
 }
 assert.equal(stepIndex(0,-1),14);
 assert.equal(stepIndex(14,1),0);
 assert.deepEqual(speeds,[1400,330]);
});
