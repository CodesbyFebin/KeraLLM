import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {collections,references} from '../studio/public/docs/catalog.mjs';

test('KeraDocs has unique guide/tutorial/reference IDs and real source files',async()=>{
 const all=Object.values(collections).flat();
 assert.equal(all.length,26);assert.equal(new Set(all.map(x=>x.id)).size,all.length);
 for(const collection of [collections.Guides,collections.Tutorials])for(const item of collection){
  assert.ok(item.ml&&item.title&&item.desc&&item.steps.length);
  assert.ok(item.steps.every(s=>s.title&&(s.body||s.code)));
  if(item.action)assert.match(item.action.href,/^\.\.\//);
 }
 for(const item of references){
  assert.match(item.file,/^[A-Z0-9_-]+\.md$/);
  const content=await readFile(new URL('../../../docs/'+item.file,import.meta.url),'utf8');
  assert.ok(content.length>100);
 }
});
