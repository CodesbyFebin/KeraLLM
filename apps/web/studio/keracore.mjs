/** The exact supplied experimental checkpoint, never a model registry or arbitrary ZIP parser. */
export async function sha256(blob){
 const bytes=blob instanceof Blob?await blob.arrayBuffer():blob;
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
}
async function checkFile(file,expected,name){
 if(!(file instanceof Blob)||file.size!==expected.bytes||await sha256(file)!==expected.sha256)throw Error(name+': size or SHA-256 mismatch');
}
export async function unpackCheckpoint(archive,manifest,onProgress=()=>{}){
 if(!(archive instanceof Blob)||archive.size!==manifest.bytes)throw Error('Select the exact 50 MB master archive listed here.');
 onProgress('Checking full archive SHA-256…');
 if(await sha256(archive)!==manifest.sha256)throw Error('Archive SHA-256 mismatch; no files imported.');
 if(typeof DecompressionStream!=='function')throw Error('This browser does not support local deflate decompression.');
 const files={};
 for(const [name,entry] of Object.entries(manifest.files)){
  onProgress('Verifying '+name+'…');
  const reader=archive.slice(entry.offset,entry.offset+entry.compressed).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
  const chunks=[];let size=0;
  try{for(;;){const {value,done}=await reader.read();if(done)break;size+=value.byteLength;if(size>entry.bytes)throw Error(name+': expanded size exceeded');chunks.push(value);}}finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  const blob=new Blob(chunks);await checkFile(blob,entry,name);files[name]=blob;
 }
 return files;
}
const layouts={'emb.f32':6144*1024,'W1.f32':1024*1024,'b1.f32':1024,'W2.f32':1024*6144,'b2.f32':6144};
export async function createCheckpoint(files,manifest,wasm,onProgress=()=>{}){
 for(const name of ['config.json','vocab.json'])await checkFile(files[name],manifest.files[name],name);
 const config=JSON.parse(await files['config.json'].text()),vocab=JSON.parse(await files['vocab.json'].text());
 if(config.vocab_size!==6144||config.dim!==1024||config.hidden!==1024||config.context!==4||config.params!==13638656||!Array.isArray(vocab)||vocab.length!==6144||new Set(vocab).size!==6144||vocab.some(x=>typeof x!=='string')||vocab.slice(0,4).join(',')!=='<pad>,<bos>,<eos>,<unk>')throw Error('Unsupported model architecture or vocabulary');
 const count=Object.values(layouts).reduce((a,b)=>a+b,0),memory=new WebAssembly.Memory({initial:Math.ceil((count+1024+1024+6144)*4/65536)});
 const {instance}=await WebAssembly.instantiate(wasm,{env:{memory}}),mem=new Float32Array(memory.buffer),offsets={};let offset=0;
 for(const [name,n] of Object.entries(layouts)){
  onProgress('Loading '+name+' into WASM memory…');
  const file=files[name];await checkFile(file,manifest.files[name],name);const src=new Float32Array(await file.arrayBuffer());
  if(src.length!==n||src.some(x=>!Number.isFinite(x)))throw Error(name+': invalid tensor');
  offsets[name]=offset;mem.set(src,offset);offset+=n;
 }
 const x=offset,h=x+1024,l=h+1024,index=new Map(vocab.map((v,i)=>[v,i]));
 function logits(ids){
  const ctx=ids.slice(-4);while(ctx.length<4)ctx.unshift(1);
  mem.fill(0,x,h);
  for(const id of ctx)for(let j=0;j<1024;j++)mem[x+j]+=mem[offsets['emb.f32']+id*1024+j]/4;
  instance.exports.matvec(x*4,offsets['W1.f32']*4,offsets['b1.f32']*4,h*4,1024,1024);
  for(let j=h;j<l;j++)mem[j]=Math.tanh(mem[j]);
  instance.exports.matvec(h*4,offsets['W2.f32']*4,offsets['b2.f32']*4,l*4,1024,6144);
  return mem.subarray(l,l+6144);
 }
 function tokenize(prompt){
  const words=String(prompt).normalize('NFC').trim().split(/\s+/).filter(Boolean);
  if(!words.length||words.length>128||prompt.length>1000)throw Error('Enter 1–128 words (at most 1000 characters).');
  const ids=words.map(w=>index.get(w)??3);
  if(ids.every(id=>id===3))throw Error('None of these words appear in the supplied vocabulary.');
  return {ids,unknown:ids.filter(id=>id===3).length};
 }
 function generate(prompt,maxWords=24,onWord=()=>{}){
  if(!Number.isInteger(maxWords)||maxWords<1||maxWords>64)throw Error('Vocabulary token limit must be 1–64.');
  const {ids,unknown}=tokenize(prompt),words=[];
  const start=performance.now();
  for(let i=0;i<maxWords;i++){
   const scores=logits(ids);let pick=2;
   for(let j=4;j<scores.length;j++)if(scores[j]>scores[pick])pick=j;
   if(!Number.isFinite(scores[pick]))throw Error('Non-finite logits');
   if(pick===2)break;
   ids.push(pick);words.push(vocab[pick]);onWord(vocab[pick]);
  }
  return {text:words.join(' '),tokens:words.length,unknown,ms:Math.round(performance.now()-start),runtime:'WebAssembly'};
 }
 return {generate,tokenize,logits};
}
