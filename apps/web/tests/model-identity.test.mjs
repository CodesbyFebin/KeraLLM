import {test} from 'node:test';
import assert from 'node:assert/strict';
import {inferenceIdentity,modelIds} from '../studio/model-guidance.mjs';
test('model label describes the actual upstream provider and does not assert a KeraLLM checkpoint',()=>{
 assert.match(inferenceIdentity('transformers'),/SmolLM2-135M/);
 for(const gpuModel of modelIds)assert.match(inferenceIdentity('webllm',{gpuModel}),new RegExp(gpuModel));
 assert.match(inferenceIdentity('wllama',{gguf:{name:'Stories-15M.gguf'}}),/Stories-15M.gguf.*unverified/);
 assert.match(inferenceIdentity('cloud'),/not verified/);
 assert.match(inferenceIdentity('chrome'),/not exposed/);
 assert.match(inferenceIdentity('hybrid'),/depends/);
});
