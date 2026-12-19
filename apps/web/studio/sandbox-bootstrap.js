/* Runs in an iframe without allow-same-origin. No notebook code runs here. */
(()=>{
 let started=false;
 parent.postMessage({type:'kerallm-notebook-ready-v1'},'*');
 addEventListener('message',event=>{
  if(started||event.source!==parent||event.origin==='null'||event.data?.type!=='kerallm-notebook-run-v1'||event.ports.length!==1)return;
  started=true;
  const port=event.ports[0];
  const {files,cells,dataset}=event.data;
  if(!Array.isArray(files)||files.length!==6||files.some(f=>!(f instanceof ArrayBuffer))){port.postMessage({type:'error',text:'Invalid notebook runtime files'});return;}
  let worker,workerURL,output=0;
  const finish=()=>{worker?.terminate();if(workerURL)URL.revokeObjectURL(workerURL);};
  try{
   // The worker is a blob of bundled, trusted scripts, not user source.
   workerURL=URL.createObjectURL(new Blob([files[0],'\n',files[1],'\n',files[2]],{type:'text/javascript'}));
   worker=new Worker(workerURL);
   worker.onmessage=({data})=>{
    if(!data||!['output','ready','done','error'].includes(data.type))return;
    const text=String(data.text??'').slice(0,Math.max(0,200000-output));output+=text.length;
    if(data.type!=='output'||text)port.postMessage({type:data.type,text});
    if(data.type==='done'||data.type==='error')finish();
   };
   worker.onerror=e=>{port.postMessage({type:'error',text:String(e.message||'Notebook worker failed')});finish();};
   worker.postMessage({cells,dataset,wasm:files[3],stdlib:files[4],lock:files[5]},[files[3],files[4],files[5]]);
  }catch(e){port.postMessage({type:'error',text:String(e.message||e)});finish();}
 });
})();
