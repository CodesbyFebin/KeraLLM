import {datasetToArrow,boundedSelect} from './sql-core.mjs';
import {tableToIPC} from 'apache-arrow';
import * as duckdb from '@duckdb/duckdb-wasm';
const $=id=>document.getElementById(id);
let worker=null, epoch=0, result=null, running=false, timer=null;
function stop(message=''){
 epoch++;
 clearTimeout(timer);timer=null;
 worker?.terminate();worker=null;running=false;
 $('sqlRun').disabled=false;$('sqlStop').disabled=true;
 if(message)$('sqlStatus').textContent=message;
}
export function resetSQL(){
 stop();result=null;$('sqlOutput').textContent='';$('sqlStatus').textContent='';$('sqlArrow').disabled=true;$('sqlJSON').disabled=true;
}
function download(name,bytes,type){
 const url=URL.createObjectURL(new Blob([bytes],{type}));
 const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export function initSQL(dataset){
 $('sqlStop').onclick=()=>stop('SQL run stopped.');
 $('sqlJSON').onclick=()=>{if(result)download('kerallm-query.json',result.json,'application/json');};
 $('sqlArrow').onclick=()=>{if(result?.ipc)download('kerallm-query.arrow',result.ipc,'application/vnd.apache.arrow.stream');};
 $('sqlRun').onclick=async()=>{
  if(running)return;
  resetSQL();
  let statement,table;
  try{statement=boundedSelect($('sqlQuery').value);table=datasetToArrow(dataset());}
  catch(e){$('sqlStatus').textContent=e.message;return;}
  const id=++epoch,started=performance.now();
  running=true;$('sqlRun').disabled=true;$('sqlStop').disabled=false;$('sqlStatus').textContent='Loading local SQL engine (first run downloads the same-origin WASM asset)…';
  timer=setTimeout(()=>{if(id===epoch)stop('SQL runtime timed out after 60 seconds.');},60000);
  let db,conn;
  try{
   // Fixed URL relative to the Studio app, not a third-party CDN.
   if(!(await duckdb.getPlatformFeatures()).wasmExceptions)throw Error('This browser lacks WebAssembly exception handling required by the SQL engine. Update your browser.');
   if(id!==epoch)return;
   worker=new Worker(new URL('./duckdb/duckdb-browser-eh.worker.js',location.href));
   db=new duckdb.AsyncDuckDB(new duckdb.VoidLogger(),worker);
   await db.instantiate(new URL('./duckdb/duckdb-eh.wasm',location.href).href);
   if(id!==epoch)return;
   await db.open({maximumThreads:1,allowUnsignedExtensions:false,query:{castBigIntToDouble:false}});
   conn=await db.connect();
   await conn.query("SET memory_limit='128MB'");
   await conn.query("SET autoinstall_known_extensions=false");
   await conn.query("SET autoload_known_extensions=false");
   await conn.query("SET enable_external_access=false");
   await conn.query("SET lock_configuration=true");
   await conn.insertArrowTable(table,{name:'dataset',create:true});
   if(id!==epoch)return;
   $('sqlStatus').textContent='Executing local SQL…';
   const output=await conn.query(statement);
   if(id!==epoch)return;
   const clipped=output.numRows>200,sample=output.slice(0,200);
   const json=JSON.stringify(sample.toArray().map(row=>row.toJSON()),(_,v)=>typeof v==='bigint'?v.toString():v,null,2);
   if(json.length>200000)throw Error('Result text exceeds 200,000 characters. Select fewer or smaller values.');
   const ipc=tableToIPC(sample,'stream');
   if(ipc.byteLength>5*1024*1024)throw Error('Arrow result exceeds 5 MiB. Select fewer or smaller values.');
   result={json,ipc};
   $('sqlOutput').textContent=json;
   $('sqlArrow').disabled=false;$('sqlJSON').disabled=false;
   const message=sample.numRows+' result rows'+(clipped?' (first 200; more rows exist)':'')+' · '+Math.round(performance.now()-started)+' ms · DuckDB WASM';
   stop(message);
  }catch(e){if(id===epoch)stop('SQL failed: '+String(e.message||e).slice(0,1000));}
  finally{
   // Worker termination cancels all work and discards the disposable in-memory database.
   // No handle or dataset persists outside the existing local workspace.
   if(id===epoch)stop();
  }
 };
}
