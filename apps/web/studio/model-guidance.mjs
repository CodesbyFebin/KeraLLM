// Exact IDs and memory estimates from installed WebLLM catalog; not download sizes or measured GPU memory.
export const modelIds=['Qwen3-0.6B-q4f16_1-MLC','Qwen3-1.7B-q4f16_1-MLC','Qwen3-4B-q4f16_1-MLC'];
export function recommend({adapter,shaderF16,ram}){return !adapter||!shaderF16?{provider:'transformers',model:'onnx-community/SmolLM2-135M-Instruct-ONNX'}:{provider:'webllm',model:modelIds[!ram||ram<=4?0:ram<=8?1:2]};}
export const modelCard={
 transformers:'SmolLM2-135M-Instruct · ONNX q4. Base: HuggingFaceTB/SmolLM2-135M-Instruct. CPU WASM. Base model license: Apache-2.0. Upstream card: https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct . Converted artifact origin: onnx-community/SmolLM2-135M-Instruct-ONNX; conversion terms not independently verified. Small general model, Malayalam quality not verified.',
 webllm:'Selected upstream MLC catalog build; source and memory estimate shown by device probe. Check base and compiled artifact terms before redistribution. No Malayalam quality certification.',
 wllama:'User-supplied GGUF. Model origin, license and capability cannot be verified from the filename.',
 chrome:'Browser-provided native LanguageModel. Browser vendor controls weights and terms; Malayalam support is not established.',
 cloud:'Configured gateway; actual model, weights and license are deployment-specific. Cloud sends requests only with consent.'
};

export function modelDetails(provider,id){
 if(provider==='webllm'&&modelIds.includes(id)){
  const base=id.split('-q4')[0],source='https://huggingface.co/Qwen/'+base;
  return modelCard.webllm+' Base '+base+' is Apache-2.0: '+source+'. Compiled artifact: https://huggingface.co/mlc-ai/'+id;
 }
 return modelCard[provider]||'Unknown model.';
}

// A workspace brand is not evidence of the checkpoint being executed.
export function inferenceIdentity(provider,{gpuModel,gguf}={}){
 if(provider==='transformers')return 'SmolLM2-135M-Instruct · upstream ONNX q4';
 if(provider==='webllm')return modelIds.includes(gpuModel)?gpuModel+' · upstream MLC':'WebLLM · model not selected';
 if(provider==='wllama')return gguf?.name?'Imported GGUF: '+gguf.name+' (identity unverified)':'wllama · import GGUF weights';
 if(provider==='chrome')return 'Browser-native LanguageModel · checkpoint not exposed';
 if(provider==='cloud')return 'Authenticated gateway · checkpoint not verified by browser';
 if(provider==='auto')return 'KeraRouter · local task-aware engines';
 if(provider==='keratranslate')return 'OPUS-MT English → Malayalam · third-party int8 ONNX';
 if(provider==='keramanglish')return 'KeraManglish · rule-based';
 if(provider==='keraguard')return 'KeraGuard · limited prompt heuristic';
 if(provider==='kerarag')return 'KeraRAG · multilingual E5 source retrieval';
 if(provider==='keraknowledge')return 'KeraKnowledge · Wikidata CC0 source retrieval';
 if(provider==='hybrid')return 'Hybrid · actual checkpoint depends on selected runtime';
 return 'Unknown model';
}
