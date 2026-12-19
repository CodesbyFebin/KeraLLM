import test from 'node:test';import assert from 'node:assert/strict';import {readFile} from 'node:fs/promises';
import {compileKeraCore} from '../studio/compile-keracore.mjs';
import {createCheckpoint,unpackCheckpoint,sha256} from '../studio/keracore.mjs';
import manifest from '../studio/keracore-manifest.json' with {type:'json'};
test('real WASM dot products match independent reference arithmetic',async()=>{
 const memory=new WebAssembly.Memory({initial:1}),wasm=await compileKeraCore(),{instance}=await WebAssembly.instantiate(wasm,{env:{memory}}),a=new Float32Array(memory.buffer);
 a.set([2,-3,1,4,5,6,7,8]); // 2 inputs, 2x2 matrix, 2 biases
 instance.exports.matvec(0,8,24,32,2,2);
 assert.deepEqual(Array.from(a.slice(8,10)),[2*1-3*5+7,2*4-3*6+8]);
});
test('untrusted archive is rejected before extraction',async()=>{await assert.rejects(unpackCheckpoint(new Blob(['bad']),manifest),/exact 50 MB/);const b=new Blob(['abc']);assert.equal(await sha256(b),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');});
test('actual uploaded checkpoint produces real Malayalam continuation',{skip:!process.env.KERALLM_CORE_ZIP},async()=>{
 const f=new Blob([await readFile(process.env.KERALLM_CORE_ZIP)]),files=await unpackCheckpoint(f,manifest),model=await createCheckpoint(files,manifest,await compileKeraCore());
 assert.ok(model.logits([4,25]).some(n=>n!==0));const r=model.generate('ഞാൻ വീട്ടിൽ',12);assert.equal(r.runtime,'WebAssembly');assert.ok(r.tokens>0);assert.match(r.text,/[\u0D00-\u0D7F]/u);assert.throws(()=>model.generate('xyzzyunknown'),/None/);
 console.log('Actual uploaded model continuation:',r.text);
});
