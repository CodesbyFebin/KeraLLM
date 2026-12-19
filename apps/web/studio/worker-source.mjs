/** Root-scoped PWA: cache only public Studio files, never API/authenticated routes. */
export function workerSource(version,assets){
 const cache='kerallm-app-'+version;
 return `const CACHE=${JSON.stringify(cache)},FILES=${JSON.stringify(assets)};
const PUBLIC=new Set(FILES);
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>(k.startsWith('kerallm-app-')||k.startsWith('kerallm-studio-'))&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const req=event.request,u=new URL(req.url);
 if(req.method!=='GET'||u.origin!==location.origin||req.headers.has('authorization')||u.pathname.startsWith('/api/'))return;
 if(req.mode==='navigate'&&u.pathname==='/docs'){event.respondWith(Response.redirect(new URL('/studio/docs/index.html',location.origin).href,302));return;}
 if(req.mode==='navigate'&&u.pathname==='/'){
  event.respondWith(fetch(req).catch(()=>Response.redirect(new URL('/studio/index.html',location.origin).href,302)));return;
 }
 if(req.mode==='navigate'&&['/lab','/cloud','/voice','/settings'].includes(u.pathname)){
  event.respondWith(fetch(req).catch(async()=>await (await caches.open(CACHE)).match('/offline.html')||Response.error()));return;
 }
 if(!PUBLIC.has(u.pathname)&&!u.pathname.startsWith('/studio/assets/')&&!u.pathname.startsWith('/studio/ort/')&&!u.pathname.startsWith('/studio/python/')&&!['/studio/duckdb/duckdb-browser-eh.worker.js','/studio/duckdb/duckdb-eh.wasm'].includes(u.pathname))return;
 event.respondWith(caches.open(CACHE).then(async c=>{
  const cached=await c.match(req);if(cached)return cached;
  const response=await fetch(req);
  if(response.ok&&!response.headers.get('cache-control')?.includes('no-store')&&!u.search)await c.put(req,response.clone());
  return response;
 }));
});`;
}
