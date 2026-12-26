import {transformers} from './engines.js';
import {TRANSLATION,modelURL,verifyModelCache} from './native-models.mjs';

let active;
async function load(progress) {
  const t=await transformers();
  await verifyModelCache(TRANSLATION,progress);
  const cache=await caches.open('transformers-cache');
  const bytes=await (await cache.match(modelURL(TRANSLATION,'tokenizer.json'))).arrayBuffer();
  const tokenizer=new t.MarianTokenizer(JSON.parse(new TextDecoder().decode(bytes)),{
    tokenizer_class:'MarianTokenizer',eos_token:'</s>',unk_token:'<unk>',pad_token:'<pad>',model_max_length:512
  });
  const model=await t.AutoModelForSeq2SeqLM.from_pretrained(TRANSLATION.repo,{
    revision:TRANSLATION.revision,device:'wasm',dtype:TRANSLATION.dtype,local_files_only:!navigator.onLine,progress_callback:progress
  });
  return {tokenizer,model};
}
export async function translate(text,{signal,progress=()=>{},maxTokens=128}={}){
  if(!text.trim()||text.length>2000)throw Error('Translation needs 1–2,000 input characters.');
  signal?.throwIfAborted();
  if(!active){active=load(progress);active.catch(()=>{active=undefined;});}
  const {tokenizer,model}=await active;
  signal?.throwIfAborted();
  const input=tokenizer(text,{truncation:true,max_length:512});
  let output;
  try{
    output=await model.generate({...input,max_new_tokens:Math.min(256,maxTokens),do_sample:false,num_beams:1});
    signal?.throwIfAborted();
    const translated=tokenizer.batch_decode(output,{skip_special_tokens:true})[0]?.trim();
    if(!translated)throw Error('Translation returned no text');
    return translated;
  }finally{
    for(const tensor of Object.values(input))tensor?.dispose?.();
    output?.dispose?.();
  }
}
export async function releaseTranslation(){const model=active;active=undefined;if(model)await (await model.catch(()=>null))?.model.dispose();}
