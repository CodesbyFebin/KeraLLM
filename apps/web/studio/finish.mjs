import {compileKeraCore} from './compile-keracore.mjs';
import {workerSource} from './worker-source.mjs';
import {readdir,copyFile,mkdir,writeFile,readFile} from 'node:fs/promises';import {resolve,dirname} from 'node:path';import {createRequire} from 'node:module';import {createHash} from 'node:crypto';
const req=createRequire(import.meta.url);const tr=createRequire(req.resolve('@huggingface/transformers'));const ort=dirname(tr.resolve('onnxruntime-web'));const dist=resolve('public/studio');await mkdir(resolve(dist,'ort'),{recursive:true});
for(const f of await readdir(ort))if(/^ort-wasm-simd-threaded.*\.(wasm|mjs)$/.test(f))await copyFile(resolve(ort,f),resolve(dist,'ort',f));
const py=dirname(req.resolve('pyodide/package.json'));await mkdir(resolve(dist,'python'),{recursive:true});
for(const f of ['pyodide.js','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json'])await copyFile(resolve(py,f),resolve(dist,'python',f));
async function walk(dir,prefix=''){const entries=await readdir(dir,{withFileTypes:true});return (await Promise.all(entries.map(e=>e.isDirectory()?walk(resolve(dir,e.name),prefix+e.name+'/'):prefix+e.name))).flat();}
await writeFile(resolve(dist,'keracore.wasm'),await compileKeraCore());
const assets=(await walk(dist)).filter(p=>p!=='sw.js'&&(!p.endsWith('.wasm')||p.startsWith('assets/wllama-')||p==='keracore.wasm')&&!p.startsWith('ort/')&&!p.startsWith('python/'));
const rootFiles=['manifest.json','kerallm-192.png','kerallm-512.png','offline.html'];
const hash=createHash('sha256');for(const f of assets.sort())hash.update(await readFile(resolve(dist,f)));for(const f of rootFiles)hash.update(await readFile(resolve('public',f)));hash.update(await readFile(resolve(py,'package.json')));hash.update(await readFile(new URL('./worker-source.mjs',import.meta.url)));
await writeFile(resolve('public','kerallm-sw.js'),workerSource(hash.digest('hex').slice(0,16),[...rootFiles.map(f=>'/'+f),...assets.map(f=>'/studio/'+f)]));
// Retire the legacy narrower worker; it must stop intercepting before the unified root scope controls Studio.
await writeFile(resolve(dist,'sw.js'),"self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));self.addEventListener('activate',e=>e.waitUntil(self.registration.unregister()));");
