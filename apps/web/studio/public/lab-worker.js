/* A fresh dedicated worker per run, for user-authored trusted notebooks only. */
importScripts('./python/pyodide.js');
self.onmessage=async ({data})=>{
 self.onmessage=null;
 let remaining=200000;
 const send=(type,text)=>{if(type==='output'){if(remaining<=0)return;const part=String(text).slice(0,remaining);remaining-=part.length+1;self.postMessage({type,text:part});}else self.postMessage({type,text});};
 try{
  const py=await loadPyodide({indexURL:new URL('./python/',self.location.href).href,
   stdout:s=>send('output',s),stderr:s=>send('output',s)});
  py.globals.set('_dataset_json',JSON.stringify(data.dataset));
  await py.runPythonAsync('import json\ndataset = json.loads(_dataset_json)\ndel _dataset_json');
  send('ready');
  for(const [i,code] of data.cells.entries()){
   send('output','── Cell '+(i+1)+' ──');
   const result=await py.runPythonAsync(code);
   if(result!==undefined&&result!==null){send('output',String(result));if(typeof result.destroy==='function')result.destroy();}
  }
  send('done');
 }catch(e){send('error',String(e));}
};
