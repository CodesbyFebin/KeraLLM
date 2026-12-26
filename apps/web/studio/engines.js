import {events} from '../lib/stream.mjs';
import {EMBEDDING,verifyModelCache} from './native-models.mjs';
const models=new Map();
export const capabilities=()=>({wasm:typeof WebAssembly!=='undefined',webgpu:!!navigator.gpu,chrome:typeof globalThis.LanguageModel?.create==='function',online:navigator.onLine,storage:!!globalThis.indexedDB});
export async function transformers(){const t=await import('@huggingface/transformers');t.env.allowLocalModels=!navigator.onLine;t.env.useBrowserCache=true;t.env.backends.onnx.wasm.numThreads=1;t.env.backends.onnx.wasm.wasmPaths=new URL('./ort/',document.baseURI).href;return t;}
async function cached(key,load){if(!models.has(key)){const p=load();models.set(key,p);p.catch(()=>models.delete(key));}return models.get(key);}
const check=(signal)=>signal.throwIfAborted();
export async function generate(provider,messages,opts){const {signal,onText,onProgress,token,gguf,gpuModel,cloudSession,maxTokens=128}=opts;check(signal);if(!Number.isInteger(maxTokens)||maxTokens<1||maxTokens>256)throw Error('Invalid output token cap');
 if(provider==='transformers'){
  const t=await transformers();const pipe=await cached('transformers',()=>t.pipeline('text-generation','onnx-community/SmolLM2-135M-Instruct-ONNX',{device:'wasm',dtype:'q4',local_files_only:!navigator.onLine,progress_callback:p=>onProgress(p.status==='progress'?`Model: ${Math.round(p.progress)}%`:p.status)}));check(signal);
  const stop=new t.InterruptableStoppingCriteria();const abort=()=>stop.interrupt();signal.addEventListener('abort',abort,{once:true});let count=0;const start=performance.now();
  try{await pipe(messages,{max_new_tokens:maxTokens,do_sample:false,stopping_criteria:[stop],streamer:new t.TextStreamer(pipe.tokenizer,{skip_prompt:true,skip_special_tokens:true,callback_function:onText,token_callback_function:ids=>{count+=ids.length;}})});check(signal);return {tokens:count,tokensPerSecond:count/Math.max(.001,(performance.now()-start)/1000)};}finally{signal.removeEventListener('abort',abort);models.delete('transformers');await pipe.dispose();}
 }
 if(provider==='webllm'){
  if(!navigator.gpu)throw Error('WebGPU unavailable on this browser');
  const w=await import('@mlc-ai/web-llm');if(!w.prebuiltAppConfig.model_list.some(m=>m.model_id===gpuModel))throw Error('Unknown WebLLM catalog model ID');
  const engine=await cached('webllm:'+gpuModel,()=>w.CreateMLCEngine(gpuModel,{initProgressCallback:p=>onProgress(p.text)}));check(signal);const abort=()=>engine.interruptGenerate();signal.addEventListener('abort',abort,{once:true});try{const stream=await engine.chat.completions.create({messages,stream:true,stream_options:{include_usage:true},max_tokens:maxTokens});let usage;for await(const chunk of stream){check(signal);onText(chunk.choices[0]?.delta?.content||'');if(chunk.usage)usage=chunk.usage;}return Number.isInteger(usage?.completion_tokens)?{tokens:usage.completion_tokens,tokensPerSecond:usage.extra?.decode_tokens_per_s}:{};}finally{signal.removeEventListener('abort',abort);}
 }
 if(provider==='wllama'){
  if(!gguf)throw Error('Select a GGUF file in settings first');for(const key of models.keys()){if(typeof key!=='string'&&key!==gguf)await releaseGGUF(key);}const {Wllama}=await import('@wllama/wllama');const {default:wasm}=await import('@wllama/wllama/esm/wasm/wllama.wasm?url');
  const engine=await cached(gguf,async()=>{const e=new Wllama({default:wasm});try{await e.loadModel([gguf],{n_threads:1,n_ctx:2048});return e;}catch(err){await e.exit();throw err;}});check(signal);
  const stream=await engine.createChatCompletion({messages,max_tokens:maxTokens,stream:true,abortSignal:signal,chat_template_kwargs:{enable_thinking:false}});for await(const part of stream){check(signal);onText(part.choices[0]?.delta?.content||'');}return {};
 }
 if(provider==='chrome'){
  const api=globalThis.LanguageModel;if(!api)throw Error('Chrome Prompt API unavailable');const availability=await api.availability();if(availability==='unavailable')throw Error('Native model unavailable');
  const session=await api.create({signal,monitor(m){m.addEventListener('downloadprogress',e=>onProgress(`Native model: ${Math.round(e.loaded*100)}%`));}});try{for await(const chunk of session.promptStreaming(messages.map(m=>m.role+': '+m.content).join('\n'),{signal})){check(signal);onText(chunk);}}finally{session.destroy();}return {};
 }
 if(provider==='cloud'){
  if(globalThis.document?.querySelector('meta[name=kerallm-static-preview]'))throw Error('Cloud inference is unavailable on GitHub Pages.');
  if(!token)throw Error('Gateway token required');const request=async(path,body)=>{const r=await fetch('/api/'+path,{method:'POST',headers:{authorization:'Bearer '+token,'content-type':'application/json'},body:JSON.stringify(body),signal});if(!r.ok)throw Error('Gateway HTTP '+r.status);return r;};
  const prompt=messages.at(-1).content;const sid=cloudSession|| (await (await request('sessions',{title:prompt.slice(0,80)})).json()).id;
  const r=await request('chat',{session_id:sid,prompt});let done=false;for await(const e of events(r.body)){if(e.type==='token')onText(e.text||'');if(e.type==='error')throw Error(e.message);if(e.type==='done')done=true;}if(!done)throw Error('Gateway stream incomplete');return {cloudSession:sid};
 }
 throw Error('Unknown provider');
}

export async function prepareBrowserModel(kind,{gpuModel,onProgress=()=>{},signal}){
 check(signal);
 if(kind==='translation'){
  const {translate,releaseTranslation}=await import('./translate.js');
  try{await translate('Hello.',{signal,progress:p=>onProgress(p.status==='progress'?Math.round(p.progress)+'%':p.status),maxTokens:16});return 'Translation loaded and executed; verify offline after reload.';}finally{await releaseTranslation();}
 }
 if(kind==='transformers'||kind==='embedding'){
  const t=await transformers();
  const embedding=kind==='embedding';
  if(embedding)await verifyModelCache(EMBEDDING,p=>onProgress(p.status),signal);
  const pipe=await t.pipeline(embedding?'feature-extraction':'text-generation',embedding?EMBEDDING.repo:'onnx-community/SmolLM2-135M-Instruct-ONNX',{...(embedding?{revision:EMBEDDING.revision}:{}),device:'wasm',dtype:embedding?'q8':'q4',local_files_only:!navigator.onLine,progress_callback:p=>onProgress(p.status==='progress'?Math.round(p.progress)+'%':p.status)});
  try{check(signal);return 'Loaded successfully; browser cache is best-effort.';}finally{await pipe.dispose();}
 }
 if(kind==='webllm'){
  if(!navigator.gpu||!await navigator.gpu.requestAdapter())throw Error('No WebGPU adapter');
  const w=await import('@mlc-ai/web-llm');
  if(!w.prebuiltAppConfig.model_list.some(m=>m.model_id===gpuModel))throw Error('Unknown WebLLM catalog model ID');
  const engine=await w.CreateMLCEngine(gpuModel,{initProgressCallback:p=>onProgress(p.text)});
  try{check(signal);return await w.hasModelInCache(gpuModel)?'Model weights found in WebLLM cache; offline generation still requires a runtime test.':'Loaded, but WebLLM cache not confirmed.';}finally{await engine.unload();}
 }
 if(kind==='chrome'){
  const api=globalThis.LanguageModel;if(!api)throw Error('Chrome Prompt API unavailable');
  const available=await api.availability();if(available==='unavailable')throw Error('Native model unavailable');
  const session=await api.create({signal,monitor(m){m.addEventListener('downloadprogress',e=>onProgress(Math.round(e.loaded*100)+'%'));}});
  try{check(signal);return 'Native session created; model storage managed by browser.';}finally{session.destroy();}
 }
 throw Error('Unknown model preparation target');
}
export async function releaseGGUF(file){
 if(!file||!models.has(file))return;
 const engine=await models.get(file).catch(()=>null);models.delete(file);if(engine)await engine.exit();
}
