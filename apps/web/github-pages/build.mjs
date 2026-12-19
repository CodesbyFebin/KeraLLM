import {cp, mkdir, readFile, readdir, rm, writeFile, copyFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {workerSource} from './worker.mjs';
import {injectPolicy} from './policies.mjs';

const web=fileURLToPath(new URL('../',import.meta.url));
const out=resolve(web,'.next/pages-preview/KeraLLM');
const base='/KeraLLM/';
const source=resolve(web,'public');
await rm(out,{recursive:true,force:true});
await mkdir(out,{recursive:true});
await cp(resolve(source,'studio'),resolve(out,'studio'),{recursive:true});
for(const f of ['favicon.svg','favicon.ico','kerallm-192.png','kerallm-512.png','llms.txt'])await copyFile(resolve(source,f),resolve(out,f));
for(const f of ['index.html','server.html','preview.css','preview.js'])await copyFile(resolve(web,'github-pages',f),resolve(out,f));
await copyFile(resolve(web,'app/ecosystem-home.css'),resolve(out,'ecosystem-home.css'));
await writeFile(resolve(out,'.nojekyll'),'');
async function walk(dir,prefix=''){
 const entries=await readdir(dir,{withFileTypes:true});
 return (await Promise.all(entries.map(e=>e.isDirectory()?walk(resolve(dir,e.name),prefix+e.name+'/'):prefix+e.name))).flat();
}
function projectPaths(text){
 return text.replaceAll('/studio/',base+'studio/')
   .replaceAll('/kerallm-sw.js',base+'kerallm-sw.js')
   .replaceAll('/manifest.json',base+'manifest.json')
   .replaceAll('/favicon.svg',base+'favicon.svg')
   .replaceAll('/favicon.ico',base+'favicon.ico')
   .replaceAll('/kerallm-192.png',base+'kerallm-192.png')
   .replaceAll('/kerallm-512.png',base+'kerallm-512.png')
   .replace(/href=(["'])\/\1/g,(_,q)=>'href='+q+base+q)
   .replace(/href=(["'])\/lab\1/g,(_,q)=>'href='+q+base+'studio/index.html#lab'+q)
   .replace(/href=(["'])\/lab#competitions\1/g,(_,q)=>'href='+q+base+'server.html#competitions'+q)
   .replace(/href=(["'])\/cloud\1/g,(_,q)=>'href='+q+base+'server.html#cloud'+q)
   .replace(/href:\s*'\/'/g,"href:'"+base+"'")
   .replace(/href:\s*'\/lab#(datasets|competitions)'/g,(_,section)=>"href:'"+base+"server.html#"+section+"'")
   .replace(/scope:\s*(['"`])\/\1/g,(_,q)=>'scope:'+q+base+q);
}
const bootstrap=await readFile(resolve(web,'studio/sandbox-bootstrap.js'));
const bootstrapHash=createHash('sha256').update(bootstrap).digest('base64');
for(const f of await walk(resolve(out,'studio'),'studio/')){
 // Vendor runtime files are copied untouched. Rewrite compiled app literals and local navigation.
 if(!/\.(?:html|js|mjs|css)$/.test(f)||/studio\/(?:ort|python|duckdb|licenses)\//.test(f))continue;
 const file=resolve(out,f);
 let text=projectPaths(await readFile(file,'utf8'));
 if(f.endsWith('.html')&&f!=='studio/lab-sandbox.html')text=injectPolicy(text,f==='studio/index.html',bootstrapHash);
 if(f==='studio/index.html'){
  text=text.replace('</head>','<meta name="kerallm-static-preview" content="true"><meta name="referrer" content="no-referrer"></head>')
    .replace('Hybrid · consented cloud / local WASM','Hybrid · local WASM only')
    .replace('<option value="cloud">Authenticated gateway · cloud</option>','<option value="cloud" disabled>Cloud · server required</option>')
    .replace('KeraLab · Server workspace','KeraLab · Local workspace')
    .replace('Cloud workspace · MCP &amp; media','Cloud services · server required')
    .replace('Cloud workspace · MCP & media','Cloud services · server required')
    .replace('Open media workspace →','Media workspace · server required →')
    .replace('<main>','<main><div class="preview-notice" style="padding:8px 12px;background:#163f39;color:#d7ecb4;font-size:12px">GitHub Pages preview · local tools only. <a href="'+base+'server.html" style="color:inherit">Authenticated services require a server.</a></div>');
 }
 if(f==='studio/tour/steps.mjs')text=text.replace('or consented cloud engine','engine').replace('and open the authenticated media workspace','; media generation requires a server').replace('Authenticate to upload, inspect and manage private datasets.','Private dataset management requires a server.').replace('Authenticate to publish challenges or submit predictions for real exact-match scoring.','Competitions require a server.');
 await writeFile(file,text);
}
for(const f of ['index.html','server.html']){const file=resolve(out,f);await writeFile(file,injectPolicy(await readFile(file,'utf8')));}
const manifest=JSON.parse(await readFile(resolve(source,'manifest.json'),'utf8'));
Object.assign(manifest,{id:base,start_url:base,scope:base,description:'KeraLLM local browser preview; authenticated services require a separate server.'});
for(const icon of manifest.icons)icon.src=base+icon.src.slice(1);
for(const f of ['manifest.json','studio/manifest.webmanifest'])await writeFile(resolve(out,f),JSON.stringify(manifest));
const files=(await walk(out)).filter(f=>f!=='.nojekyll'&&f!=='studio/sw.js');
const precache=files.filter(f=>!/^studio\/(?:ort|python|duckdb)\//.test(f)&&(!f.endsWith('.wasm')||f.startsWith('studio/assets/wllama-')||f==='studio/keracore.wasm'));
// Essential shell files must be available before a new version activates;
// other assets, including pronunciation recordings, are independently repairable.
const requiredFiles=['index.html','server.html','preview.css','preview.js','ecosystem-home.css','manifest.json','studio/index.html',...precache.filter(f=>/^studio\/assets\/index-.*\.(?:js|css)$/.test(f)),...precache.filter(f=>/^studio\/(?:learn|tour|docs)\/[^/]+\.(?:html|js|mjs|css)$/.test(f))];
for(const f of requiredFiles)if(!precache.includes(f))throw Error('Missing essential preview file: '+f);
const required=[base,...new Set(requiredFiles.map(f=>base+f))];
const optional=precache.filter(f=>!requiredFiles.includes(f)).map(f=>base+f);
const hash=createHash('sha256');
for(const f of files.sort())hash.update(await readFile(resolve(out,f)));
// Include worker logic, policy and the precise cache inventory in the revision.
hash.update(await readFile(new URL('./worker.mjs',import.meta.url)));
hash.update(JSON.stringify({required,optional}));
const version=hash.digest('hex').slice(0,16);
await writeFile(resolve(out,'kerallm-sw.js'),workerSource({base,version,required,optional,files:files.map(f=>base+f)}));
console.log('Built GitHub Pages preview:',out,'('+required.length+' required, '+optional.length+' optional)');
