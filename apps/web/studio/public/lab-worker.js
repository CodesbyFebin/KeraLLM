/* Appended to the bundled Pyodide scripts in a sandbox-owned blob worker.
 * The only available fetch is a closed, in-memory runtime file lookup.
 * The opaque iframe and its inherited worker CSP are the browser boundary.
 */
self.onmessage=async ({data})=>{
 self.onmessage=null;
 let remaining=200000;
 const send=(type,text)=>{if(type==='output'){if(remaining<=0)return;const part=String(text).slice(0,remaining);remaining-=part.length+1;self.postMessage({type,text:part});}else self.postMessage({type,text});};
 try{
  const base='https://kerallm-notebook-runtime.invalid/';
  const files=new Map([[base+'pyodide.asm.wasm',[data.wasm,'application/wasm']],[base+'python_stdlib.zip',[data.stdlib,'application/zip']]]);
  Object.defineProperty(self,'fetch',{configurable:false,writable:false,value:async input=>{
   const key=typeof input==='string'?input:input?.url||String(input);
   const asset=files.get(key);
   if(!asset)throw Error('Notebook network access disabled');
   return new Response(asset[0],{headers:{'Content-Type':asset[1]}});
  }});
  const py=await loadPyodide({indexURL:base,packageBaseUrl:base,lockFileContents:new TextDecoder().decode(data.lock),jsglobals:Object.freeze(Object.create(null)),createPyodideModule:self._createPyodideModule,
   stdout:s=>send('output',s),stderr:s=>send('output',s)});
  files.clear();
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
