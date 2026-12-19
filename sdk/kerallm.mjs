/** Node/browser client for the real authenticated KeraLLM gateway. */
function validateBase(value){
 const url=new URL(value);
 if(url.username||url.password||url.search||url.hash||!(url.protocol==='https:'||(url.protocol==='http:'&&['localhost','127.0.0.1','[::1]'].includes(url.hostname))))throw Error('Use HTTPS or an HTTP loopback gateway');
 return url.href.replace(/\/$/,'');
}
const sessionId=id=>{if(typeof id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id))throw Error('Invalid session ID');return id;};
export class KeraLLM {
 #token;
 constructor({base='http://127.0.0.1:8000',token}={}){
  if(typeof token!=='string'||!token.trim())throw Error('Bearer token required');
  this.base=validateBase(base);this.#token=token;
 }
 async #request(path,{method='GET',body,signal,authenticated=true}={}){
  const headers=authenticated?{Authorization:'Bearer '+this.#token}:{};
  if(body!==undefined)headers['Content-Type']='application/json';
  const res=await fetch(this.base+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),signal,redirect:'error',cache:'no-store'});
  if(!res.ok)throw Error('KeraLLM HTTP '+res.status);
  return res;
 }
 async health(){return (await this.#request('/health',{authenticated:false})).json();}
 async capabilities(){return (await this.#request('/capabilities')).json();}
 async createSession(title='New chat'){return (await this.#request('/sessions',{method:'POST',body:{title}})).json();}
 async sessions(){return (await this.#request('/sessions')).json();}
 async messages(id){return (await this.#request('/sessions/'+sessionId(id))).json();}
 async deleteSession(id){return (await this.#request('/sessions/'+sessionId(id),{method:'DELETE'})).json();}
 async *chat(id,prompt,{signal}={}){
  const r=await this.#request('/chat',{method:'POST',body:{session_id:sessionId(id),prompt},signal});
  if(!r.body)throw Error('No response stream');
  const reader=r.body.pipeThrough(new TextDecoderStream()).getReader();let pending='',done=false;
  try{
   while(!done){
    const chunk=await reader.read();
    if(chunk.done)break;
    pending+=chunk.value;
    if(pending.length>4*1024*1024)throw Error('NDJSON buffer limit exceeded');
    let newline;
    while((newline=pending.indexOf('\n'))>=0){
     const line=pending.slice(0,newline);pending=pending.slice(newline+1);
     if(!line.trim())continue;
     const event=JSON.parse(line);
     if(event.type==='error')throw Error('KeraLLM inference failed');
     if(!['token','tool','done'].includes(event.type))throw Error('Unknown gateway event');
     if(event.type==='done'){done=true;yield event;break;}
     yield event;
    }
   }
   if(!done)throw Error('Gateway stream ended without completion');
  }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
 }
}
