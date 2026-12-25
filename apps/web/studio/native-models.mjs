import {storageQuota,quotaMessage} from './storage-quota.mjs';
// Versions are independent upstream artifacts, not KeraLLM-trained weights.
export const EMBEDDING = Object.freeze({
  repo:'Xenova/multilingual-e5-small', revision:'761b726dd34fb83930e26aab4e9ac3899aa1fa78',
  requiredBytes:140_000_000, dtype:'q8',
  weights:{'onnx/model_quantized.onnx':'f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193','tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
});
export const TRANSLATION = Object.freeze({
  repo:'akm9191/opus-mt-en-ml-int8-onnx', revision:'f46c4b34a8b83c8e825de869de16e30fd1029a32',
  requiredBytes:90_000_000, dtype:'q8',
  weights:{
    'onnx/encoder_model_quantized.onnx':'43276f6a5e69efa0377b82adc9dff0ae018be340c4f4a179b6cd74e0d66f5365',
    'onnx/decoder_model_merged_quantized.onnx':'ed69a7e5e7461fb3029c1aadc254fedaee9abdc1c5a462002b51dcbce2740be1',
    'tokenizer.json':'f129181a0e41b62c67b44e5d0bcb4585e9a6edfa5748f2043e5fada2e6e27068',
    'config.json':'5fc9dab47f3453afa6d064e13433b4e836a3a71cbf4da84db8ec29486cd08949'
  }
});
export const modelURL=(model,file)=>`https://huggingface.co/${model.repo}/resolve/${model.revision}/${file}`;
export async function sha256(buffer){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',buffer))].map(x=>x.toString(16).padStart(2,'0')).join('');}

const verified=new Set();
// Use precisely the Cache API keys used by Transformers.js. Fail closed on a
// corrupt weight or a quota rejection; a successful download is not evidence
// of offline availability unless the bytes actually persisted.
export async function verifyModelCache(model,progress=()=>{},signal){
 const cache=await caches.open('transformers-cache');
 const pending=[];
 for(const [file,digest] of Object.entries(model.weights)){
  const url=modelURL(model,file);
  const cached=await cache.match(url);
  if(verified.has(url)&&cached)continue;
  pending.push({file,digest,url,cached});
 }
 if(pending.some(x=>!x.cached)){
  const quota=await storageQuota(model.requiredBytes);
  if(quota.supported&&!quota.enough)throw Error(quotaMessage(quota));
 }
 for(const {file,digest,url,cached} of pending){
  signal?.throwIfAborted();
  progress({status:(cached?'Verifying ':'Downloading ')+file});
  const response=cached||await fetch(url,{signal,credentials:'omit',referrerPolicy:'no-referrer'});
  if(!response.ok)throw Error('Model file HTTP '+response.status+': '+file);
  const data=await response.arrayBuffer();
  if(await sha256(data)!==digest){
   await cache.delete(url);verified.delete(url);
   throw Error('Model integrity mismatch: '+file);
  }
  if(!cached)await cache.put(url,new Response(data,{headers:{'content-type':response.headers.get('content-type')||'application/octet-stream','content-length':String(data.byteLength)}}));
  verified.add(url);
 }
}
