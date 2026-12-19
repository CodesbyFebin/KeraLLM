/** A new version must have its essential shell before replacing an older worker.
 * Optional lesson/media/runtime assets can fail individually and be repaired.
 */
export function workerSource({base,version,required,optional,files}){
 return `const PREFIX=${JSON.stringify(base)},CACHE='kerallm-pages-${version}',REQUIRED=${JSON.stringify(required)},OPTIONAL=${JSON.stringify(optional)},FILE_LIST=[...REQUIRED,...OPTIONAL],PUBLIC=new Set(${JSON.stringify(files)});
async function fill(cache,urls){
 const missing=[];
 for(let i=0;i<urls.length;i+=8){
  const batch=urls.slice(i,i+8);
  const results=await Promise.allSettled(batch.map(async url=>{
   if(!await cache.match(url))await cache.add(new Request(url,{cache:'reload',credentials:'same-origin'}));
  }));
  for(let j=0;j<results.length;j++)if(results[j].status==='rejected')missing.push(batch[j]);
 }
 return missing;
}
async function cacheStatus(cache){
 const present=await Promise.all(FILE_LIST.map(async url=>Boolean(await cache.match(url))));
 const missing=FILE_LIST.filter((_,i)=>!present[i]);
 return {version:${JSON.stringify(version)},requiredMissing:missing.filter(url=>REQUIRED.includes(url)).length,optionalMissing:missing.filter(url=>OPTIONAL.includes(url)).length,total:FILE_LIST.length};
}
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const c=await caches.open(CACHE);
 if((await fill(c,REQUIRED)).length){await caches.delete(CACHE);throw Error('Essential app cache incomplete');}
 await fill(c,OPTIONAL);await self.skipWaiting();
})()));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('kerallm-pages-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('message',e=>{
 const port=e.ports[0];
 if(!port||!['cache-status','cache-repair'].includes(e.data?.type))return;
 const source=e.source?.url;
 if(!source||!source.startsWith(self.location.origin+PREFIX))return;
 e.waitUntil((async()=>{
  try{const cache=await caches.open(CACHE);if(e.data.type==='cache-repair')await fill(cache,FILE_LIST);port.postMessage(await cacheStatus(cache));}
  catch(error){port.postMessage({error:String(error.message||error)});}
 })());
});
self.addEventListener('fetch',e=>{
 const r=e.request,u=new URL(r.url);
 if(r.method!=='GET'||u.origin!==location.origin||!u.pathname.startsWith(PREFIX)||r.headers.has('authorization')||u.search||(!PUBLIC.has(u.pathname)&&u.pathname!==PREFIX))return;
 e.respondWith(caches.open(CACHE).then(async c=>{
  const cached=await c.match(r);if(cached)return cached;
  const response=await fetch(r);
  if(response.ok&&!response.headers.get('cache-control')?.includes('no-store'))await c.put(r,response.clone());
  return response;
 }));
});`;
}
