import {transformers} from './engines.js';import {all,put} from './storage.js';
import {EMBEDDING,verifyModelCache} from './native-models.mjs';
let model;
export async function embedBatch(texts,progress=()=>{}){
 if(!model){model=verifyModelCache(EMBEDDING,progress).then(transformers).then(t=>t.pipeline('feature-extraction',EMBEDDING.repo,{revision:EMBEDDING.revision,device:'wasm',dtype:EMBEDDING.dtype,local_files_only:!navigator.onLine,progress_callback:progress}));model.catch(()=>model=undefined);}
 const output=await (await model)(texts,{pooling:'mean',normalize:true,truncation:true,max_length:512});
 try{return output.tolist();}finally{output.dispose();}
}
export async function releaseEmbedding(){const active=model;model=undefined;if(active){const pipe=await active.catch(()=>null);if(pipe)await pipe.dispose();}}
export const embeddingVersion=EMBEDDING.repo+'@'+EMBEDDING.revision;
export function chunks(text,size=800,overlap=120){const chars=Array.from(text.trim());const out=[];for(let i=0;i<chars.length;i+=size-overlap){out.push(chars.slice(i,i+size).join(''));if(i+size>=chars.length)break;}return out;}
export function similarity(a,b){if(a.length!==b.length)return -1;return a.reduce((v,x,i)=>v+x*b[i],0);}
export async function ingest(file,progress){if(file.size>20*1024*1024)throw Error('Document limit is 20 MB');let pages=[];
 if(file.name.toLowerCase().endsWith('.pdf')){const pdf=await import('pdfjs-dist');const {default:worker}=await import('pdfjs-dist/build/pdf.worker.min.mjs?url');pdf.GlobalWorkerOptions.workerSrc=worker;const task=pdf.getDocument({data:new Uint8Array(await file.arrayBuffer()),isEvalSupported:false});try{const doc=await task.promise;if(doc.numPages>100)throw Error('PDF limit is 100 pages');for(let i=1;i<=doc.numPages;i++){const page=await doc.getPage(i);pages.push({page:i,text:(await page.getTextContent()).items.map(item=>item.str||'').join(' ')});}}finally{await task.destroy();}}
 else pages=[{page:1,text:await file.text()}];
 return ingestPages(file.name,pages,progress);
}
export async function ingestPages(name,pages,progress){
 if(!Array.isArray(pages)||!pages.length||pages.length>100||pages.some(p=>!Number.isInteger(p.page)||p.page<1||typeof p.text!=='string'))throw Error('Invalid document pages');
 const records=pages.flatMap(p=>chunks(p.text).map(text=>({page:p.page,text})));if(!records.length)throw Error('No extractable text; scanned PDFs need OCR');if(records.length>500)throw Error('Document has too many chunks');const entries=[];try{for(let i=0;i<records.length;i+=4){const batch=records.slice(i,i+4);progress({status:`Indexing ${i+1}/${records.length}`});const vectors=await embedBatch(batch.map(r=>'passage: '+r.text),progress);for(const [j,r] of batch.entries())entries.push({...r,vector:vectors[j]});}await put('docs',{id:crypto.randomUUID(),name,entries,embeddingVersion});return entries.length;}finally{await releaseEmbedding();}}
export async function retrieve(query,progress){const docs=await all('docs');if(!docs.length)return [];try{const [vector]=await embedBatch(['query: '+query],progress);return docs.filter(d=>!d.embeddingVersion||d.embeddingVersion===embeddingVersion).flatMap(d=>d.entries.map(e=>({...e,name:d.name,score:similarity(vector,e.vector)}))).sort((a,b)=>b.score-a.score).slice(0,3).map(({text,page,name,score})=>({text,page,name,score}));}finally{await releaseEmbedding();}}
