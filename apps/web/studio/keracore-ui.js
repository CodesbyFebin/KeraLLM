import {get,remove} from './storage.js';
import manifest from './keracore-manifest.json';
const $=id=>document.getElementById(id),key='keracore-checkpoint';
export async function initKeraCore(){
 let worker=null,busy=false,cache=false,output=[];
 const notice=text=>$('coreStatus').textContent=text;
 function controls(){
  for(const id of ['coreArchive','coreImport','coreDelete','corePrompt','coreWords'])$(id).disabled=busy;
  $('coreGenerate').disabled=busy||!cache;$('coreStop').disabled=!busy;
 }
 async function refresh(){cache=(await get('prefs',key))?.archiveSha256===manifest.sha256;controls();return cache;}
 async function start(data){
  if(busy)return;busy=true;controls();
  try{
   if(!worker){
    worker=new Worker(new URL('./keracore-worker.js',import.meta.url),{type:'module'});
    worker.onmessage=async({data:{type,value}})=>{
     if(type==='progress')notice(value);
     if(type==='word'){output.push(value);$('coreOutput').textContent=output.join(' ');}
     if(['imported','result','error'].includes(type)){
      busy=false;
      try{await refresh();}catch(e){notice('Storage error: '+e.message);controls();return;}
      if(type==='imported'){notice(value);$('coreArchive').value='';}
      if(type==='result'){notice('Completed · WebAssembly · '+value.tokens+' vocabulary tokens · '+value.ms+' ms · '+value.unknown+' unknown input words.');if(!value.tokens)$('coreOutput').textContent='Model returned end-of-sequence without text.';}
      if(type==='error'){notice('Failed: '+value);worker.terminate();worker=null;}
     }
    };
    worker.onerror=e=>{busy=false;notice('Worker failed: '+e.message);worker?.terminate();worker=null;controls();};
   }
   worker.postMessage(data);
  }catch(e){busy=false;controls();notice('Failed: '+e.message);}
 }
 $('coreImport').onclick=()=>{
  const f=$('coreArchive').files[0];if(!f){notice('Select the uploaded master archive.');return}
  if(!confirm('Validate the supplied archive and keep 55 MB of checkpoint tensors in browser storage? No upload occurs.'))return;
  start({type:'import',file:f});
 };
 $('coreGenerate').onclick=()=>{output=[];$('coreOutput').textContent='';notice('Loading experimental checkpoint…');start({type:'generate',prompt:$('corePrompt').value,maxWords:Number($('coreWords').value)});};
 $('coreStop').onclick=async()=>{if(!busy)return;worker?.terminate();worker=null;busy=false;await refresh();notice('Stopped; any previously saved checkpoint is retained.');};
 $('coreDelete').onclick=async()=>{if(busy||!cache||!confirm('Remove the saved experimental KeraCore checkpoint from this browser?'))return;worker?.terminate();worker=null;try{await remove('prefs',key);await refresh();notice('Checkpoint removed.');$('coreOutput').textContent='';}catch(e){notice(e.message);}};
 try{notice(await refresh()?'Verified archive previously imported. Tensors revalidated when loaded.':'No saved KeraCore checkpoint.');}catch(e){notice('Storage unavailable: '+e.message);controls();}
}
