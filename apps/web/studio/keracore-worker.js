import manifest from './keracore-manifest.json';
import {unpackCheckpoint,createCheckpoint} from './keracore.mjs';
import {get,put} from './storage.js';
const key='keracore-checkpoint';let model,busy=false;
const send=(type,value)=>postMessage({type,value});
const progress=value=>send('progress',value);
async function load(files){
 const r=await fetch('/studio/keracore.wasm');if(!r.ok)throw Error('WASM runtime HTTP '+r.status);
 return createCheckpoint(files,manifest,await r.arrayBuffer(),progress);
}
self.onmessage=async({data})=>{
 if(busy)return;busy=true;
 try{
  if(data.type==='import'){
   const files=await unpackCheckpoint(data.file,manifest,progress);
   // Fail closed before saving and reporting a successful import.
   model=await load(files);
   await put('prefs',{id:key,files,archiveSha256:manifest.sha256});
   send('imported','Checkpoint tensors validated and cached on this device.');
  }else if(data.type==='generate'){
   if(!model){const cached=await get('prefs',key);if(!cached||cached.archiveSha256!==manifest.sha256)throw Error('Import the verified checkpoint first.');model=await load(cached.files);}
   send('result',model.generate(data.prompt,data.maxWords,word=>send('word',word)));
  }else throw Error('Unknown operation');
 }catch(e){send('error',String(e.message||e));}finally{busy=false;}
};
