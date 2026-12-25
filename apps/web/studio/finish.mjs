import {compileKeraCore} from './compile-keracore.mjs';
import {workerSource} from './worker-source.mjs';
import {readdir,copyFile,mkdir,writeFile,readFile} from 'node:fs/promises';import {resolve,dirname} from 'node:path';import {createRequire} from 'node:module';import {createHash} from 'node:crypto';
const req=createRequire(import.meta.url);const tr=createRequire(req.resolve('@huggingface/transformers'));const ort=dirname(tr.resolve('onnxruntime-web'));const dist=resolve('public/studio');await mkdir(resolve(dist,'ort'),{recursive:true});
for(const f of await readdir(ort))if(/^ort-wasm-simd-threaded.*\.(wasm|mjs)$/.test(f))await copyFile(resolve(ort,f),resolve(dist,'ort',f));
const py=dirname(req.resolve('pyodide/package.json'));await mkdir(resolve(dist,'python'),{recursive:true});
for(const f of ['pyodide.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json'])await copyFile(resolve(py,f),resolve(dist,'python',f));
// Pyodide 314 ships the asm loader as an ES module. The sandbox worker is a classic
// blob worker in an opaque origin (module workers do not load there), so expose the
// default export as a global and pass it as loadPyodide({createPyodideModule}).
const asmSource=await readFile(resolve(py,'pyodide.asm.mjs'),'utf8');
if(!asmSource.includes('export default _createPyodideModule;'))throw Error('Unexpected Pyodide asm module layout');
await writeFile(resolve(dist,'python','pyodide.asm.js'),asmSource.replace('export default _createPyodideModule;','self._createPyodideModule = _createPyodideModule;').replaceAll('import.meta.url','self.location.href'));
const sql=dirname(req.resolve('@duckdb/duckdb-wasm/dist/duckdb-browser-eh.worker.js'));await mkdir(resolve(dist,'duckdb'),{recursive:true});
for(const f of ['duckdb-browser-eh.worker.js','duckdb-eh.wasm'])await copyFile(resolve(sql,f),resolve(dist,'duckdb',f));
const fontDir=dirname(req.resolve('@fontsource/noto-sans-malayalam/package.json'));
await copyFile(resolve(fontDir,'files/noto-sans-malayalam-malayalam-400-normal.woff2'),resolve(dist,'learn/malayalam.woff2'));
await copyFile(resolve(fontDir,'LICENSE'),resolve(dist,'learn/font-license.txt'));
// Bundle a narrow allowlist of repository-owned documentation for offline reading.
const {references}=await import('./public/docs/catalog.mjs');
const docsSource=new URL('../../../docs/',import.meta.url);
const refDir=resolve(dist,'docs/reference');await mkdir(refDir,{recursive:true});
for(const {file} of references){
 if(!/^[A-Z0-9_-]+\.md$/.test(file))throw Error('Invalid documentation filename');
 await copyFile(new URL(file,docsSource),resolve(refDir,file));
}

async function walk(dir,prefix=''){const entries=await readdir(dir,{withFileTypes:true});return (await Promise.all(entries.map(e=>e.isDirectory()?walk(resolve(dir,e.name),prefix+e.name+'/'):prefix+e.name))).flat();}
await writeFile(resolve(dist,'keracore.wasm'),await compileKeraCore());
const bootstrap=await readFile(new URL('./sandbox-bootstrap.js',import.meta.url),'utf8');
const bootstrapHash=createHash('sha256').update(bootstrap).digest('base64');
// Hash-authorized bootstrap, no external scripts or network, opaque sandbox.
const sandboxPolicy="default-src 'none'; script-src 'sha256-"+bootstrapHash+"' blob: 'wasm-unsafe-eval'; worker-src blob:; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'; frame-src 'none'";
await writeFile(resolve(dist,'lab-sandbox.html'),'<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="'+sandboxPolicy+'"><title>Isolated notebook</title></head><body><script>'+bootstrap+'</script></body></html>');
const assets=(await walk(dist)).filter(p=>p!=='sw.js'&&(!p.endsWith('.wasm')||p.startsWith('assets/wllama-')||p==='keracore.wasm')&&!p.startsWith('ort/')&&!p.startsWith('python/')&&!p.startsWith('duckdb/'));
await copyFile(new URL('../../../llms.txt',import.meta.url),resolve('public','llms.txt'));
const rootFiles=['manifest.json','favicon.svg','favicon.ico','kerallm-192.png','kerallm-512.png','offline.html','llms.txt'];
const hash=createHash('sha256');for(const f of assets.sort())hash.update(await readFile(resolve(dist,f)));for(const f of rootFiles)hash.update(await readFile(resolve('public',f)));hash.update(await readFile(resolve(py,'package.json')));for(const f of ['duckdb-browser-eh.worker.js','duckdb-eh.wasm'])hash.update(await readFile(resolve(dist,'duckdb',f)));hash.update(await readFile(new URL('./worker-source.mjs',import.meta.url)));
await writeFile(resolve('public','kerallm-sw.js'),workerSource(hash.digest('hex').slice(0,16),[...rootFiles.map(f=>'/'+f),...assets.map(f=>'/studio/'+f)]));
// Retire the legacy narrower worker; it must stop intercepting before the unified root scope controls Studio.
await writeFile(resolve(dist,'sw.js'),"self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));self.addEventListener('activate',e=>e.waitUntil(self.registration.unregister()));");
