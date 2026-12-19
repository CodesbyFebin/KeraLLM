import { allowed } from "../../../lib/stream.mjs";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
type Context = {params: Promise<{path: string[]}>};

async function proxy(req: Request, context: Context) {
  const {path} = await context.params;
  const name = path.join("/");
  if (!allowed(name, req.method)) return new Response("Not found", {status:404});
  const auth = req.headers.get("authorization");
  if (!auth?.startsWith("Bearer ")) return new Response("Unauthorized",{status:401});
  const base = process.env.KERALLM_API_URL;
  if (!base) return new Response("Gateway not configured", {status:503});
  const headers = new Headers({authorization:auth});
  for (const key of ["content-type","range"]) {
    const val = req.headers.get(key);
    if (val) headers.set(key,val);
  }
  try {
    const max = 13 * 1024 * 1024;
    let body: Uint8Array<ArrayBuffer> | undefined;
    if (req.method === "POST" && req.body) {
      const chunks: Uint8Array[] = [];
      const reader = req.body.getReader();
      let size = 0;
      while (true) {
        const {done,value} = await reader.read();
        if(done) break;
        size += value.length;
        if(size > max) {await reader.cancel();return new Response("Payload too large",{status:413});}
        chunks.push(value);
      }
      body = new Uint8Array(size);
      let offset=0;
      for(const chunk of chunks){body.set(chunk,offset);offset+=chunk.length;}
    }
    const r = await fetch(base.replace(/\/$/,"") + "/" + name, {
      method:req.method, headers, body, signal:req.signal, cache:"no-store", redirect:"error"
    });
    const out = new Headers({"cache-control":"private, no-store"});
    for (const k of ["content-type","content-length","content-range","accept-ranges"]) {
      const v=r.headers.get(k); if(v && k!=="content-length") out.set(k,v);
    }
    return new Response(r.body,{status:r.status,headers:out});
  } catch {
    return new Response("Gateway unavailable", {status:502});
  }
}
export const GET=proxy;
export const POST=proxy;
export const DELETE=proxy;
