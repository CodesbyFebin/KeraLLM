import {test} from 'node:test';
import assert from 'node:assert/strict';
import {hybridPlan,validateGGUF} from '../studio/hybrid.mjs';
test('hybrid routes cloud only with explicit consent, token and connectivity',()=>{
 const state={online:true,cloudConsent:true,token:'operator-token',gguf:{},downloads:true};
 assert.deepEqual(hybridPlan(state),['cloud','wllama']);
 assert.deepEqual(hybridPlan({...state,online:false}),['wllama']);
 assert.deepEqual(hybridPlan({...state,cloudConsent:false,gguf:null}),['transformers']);
 assert.deepEqual(hybridPlan({...state,localOnly:true}),['wllama']);
 assert.deepEqual(hybridPlan({online:true,cloudConsent:false,gguf:null,downloads:false}),[]);
});
test('reject invalid GGUF files; valid header alone is not model validation',async()=>{
 await assert.rejects(validateGGUF(new Blob(['not a model'])));
 const bytes=new Uint8Array(24);bytes.set([71,71,85,70,3],0);bytes[8]=1;
 const fixture=new Blob([bytes]);assert.equal(await validateGGUF(fixture),fixture);
});
