/** Determine a hybrid plan without transmitting anything. Cloud is always consent-gated. */
export function hybridPlan({online,cloudConsent,token,gguf,downloads,localOnly=false}){
 const local=gguf?'wllama':downloads?'transformers':null;
 const cloud=online&&cloudConsent&&!!token&&!localOnly;
 return [...(cloud?['cloud']:[]),...(local?[local]:[])];
}
export async function validateGGUF(file){
 if(!file||file.size<24)throw Error('Select a nonempty GGUF model file');
 const view=new DataView(await file.slice(0,24).arrayBuffer());
 if(view.getUint32(0,false)!==0x47475546||![2,3].includes(view.getUint32(4,true))||view.getBigUint64(8,true)===0n)throw Error('File does not have a supported GGUF header');
 return file;
}

// Immutable upstream artifact verified against the repository's linked SHA-256.
// General-purpose 135M model, not a trained Malayalam KeraLLM checkpoint.
export const GGUF_CANDIDATE=Object.freeze({
 name:'SmolLM2-135M-Instruct-Q4_K_M.gguf',
 url:'https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf',
 size:105454432,
 sha256:'2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d'
});
// RC3 Malayalam candidate: unsloth/Qwen3-0.6B-GGUF at a pinned revision. Qwen3 is a
// thinking model, so the wllama call passes chat_template_kwargs.enable_thinking=false.
export const GGUF_CANDIDATES=Object.freeze([
 GGUF_CANDIDATE,
 Object.freeze({
  name:'Qwen3-0.6B-Q4_K_M.gguf',
  url:'https://huggingface.co/unsloth/Qwen3-0.6B-GGUF/resolve/50968a4468ef4233ed78cd7c3de230dd1d61a56b/Qwen3-0.6B-Q4_K_M.gguf',
  size:396705472,
  sha256:'ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a'
 }),
 Object.freeze({
  name:'Qwen3-1.7B-Q4_K_M.gguf',
  url:'https://huggingface.co/unsloth/Qwen3-1.7B-GGUF/resolve/d7f544eead698dbd1f15126ef60b45a1e1933222/Qwen3-1.7B-Q4_K_M.gguf',
  size:1107409472,
  sha256:'b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897'
 })
]);
export async function downloadGGUF(signal,onProgress=()=>{},model=GGUF_CANDIDATE){
 if(!GGUF_CANDIDATES.includes(model))throw Error('Unknown pinned GGUF candidate');
 const response=await fetch(model.url,{signal,credentials:'omit',referrerPolicy:'no-referrer'});
 if(!response.ok||!response.body)throw Error('GGUF download HTTP '+response.status);
 const reader=response.body.getReader(),chunks=[];let total=0;
 try{for(;;){const r=await reader.read();if(r.done)break;total+=r.value.byteLength;if(total>model.size)throw Error('GGUF download exceeds pinned size');chunks.push(r.value);onProgress(Math.floor(total/model.size*100));}}finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
 if(total!==model.size)throw Error('GGUF download size mismatch');
 const file=new File(chunks,model.name,{type:'application/octet-stream'});
 const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()))].map(b=>b.toString(16).padStart(2,'0')).join('');
 if(digest!==model.sha256)throw Error('GGUF digest mismatch');
 return validateGGUF(file);
}

export function recommendedGGUF(ramGiB){
 // Conservative estimates, not a guarantee: runtime needs KV cache, WASM
 // memory, browser overhead and transient copies in addition to the file.
 return GGUF_CANDIDATES[Number.isFinite(ramGiB)&&ramGiB>=8?2:Number.isFinite(ramGiB)&&ramGiB>=4?1:0];
}
