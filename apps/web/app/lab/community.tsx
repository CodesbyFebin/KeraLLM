"use client";

import {useEffect,useState,useRef} from "react";

export type CommunityKind="discussions"|"models";
type Reply={id:string;body:string;display_name:string;created:number;is_owner:boolean};
type Publication={id:string;title:string;body:string;display_name:string;is_owner:boolean;votes:number;voted:boolean;reply_count:number;artifact_url:string|null;revision:string|null;license:string|null;replies?:Reply[]};

export default function Community({token,kind}:{token:string;kind:CommunityKind}){
 const [list,setList]=useState<Publication[]>([]),[selected,setSelected]=useState<Publication|null>(null);
 const [title,setTitle]=useState(""),[body,setBody]=useState(""),[name,setName]=useState(""),[confirmed,setConfirmed]=useState(false);
 const [url,setUrl]=useState(""),[revision,setRevision]=useState(""),[license,setLicense]=useState("");
 const [reply,setReply]=useState(""),[replyName,setReplyName]=useState(""),[replyConsent,setReplyConsent]=useState(false);
 const [busy,setBusy]=useState(false),[message,setMessage]=useState(""),[error,setError]=useState(false);
 const pending=useRef(false);
 const model=kind==="models";
 async function api<T>(path="",method="GET",data?:unknown,signal?:AbortSignal):Promise<T>{
  const r=await fetch("/api/lab/community/"+kind+path,{method,headers:{Authorization:"Bearer "+token,...(data!==undefined?{"Content-Type":"application/json"}:{})},body:data===undefined?undefined:JSON.stringify(data),cache:"no-store",signal});
  const result=await r.json().catch(()=>null);if(!r.ok)throw Error(typeof result?.detail==="string"?result.detail:"Request failed ("+r.status+")");return result;
 }
 const refresh=async()=>setList(await api<Publication[]>());
 const open=async(id:string)=>setSelected(await api<Publication>("/"+id));
 const action=async(fn:()=>Promise<void>)=>{
  if(pending.current)return;pending.current=true;setBusy(true);setMessage("");setError(false);
  try{await fn();}catch(e){setMessage(e instanceof Error?e.message:String(e));setError(true);}finally{pending.current=false;setBusy(false);}
 };
 useEffect(()=>{
  const controller=new AbortController();
  setBusy(true);pending.current=true;
  api<Publication[]>("","GET",undefined,controller.signal).then(setList).catch(e=>{if(!controller.signal.aborted){setMessage(String(e));setError(true);}}).finally(()=>{if(!controller.signal.aborted){pending.current=false;setBusy(false);}});
  return()=>controller.abort();
 // Parent remounts with a distinct key when switching sections or authentication.
 // eslint-disable-next-line react-hooks/exhaustive-deps
 },[token,kind]);
 return <><div role="status" aria-live="polite" className={error?"lab-status lab-error":"lab-status"}>{message||(busy?"Working…":"")}</div><div className="lab-columns">
  <div className="lab-panel"><h2>{model?"Community model cards":"Community discussions"}</h2><p>{model?"Cards describe contributor-supplied artifacts; no weights are hosted or verified here.":"Published posts are visible to other authenticated accounts. No public moderation service is configured."}</p>
   {list.map(p=><button className="lab-list" disabled={busy} key={p.id} onClick={()=>void action(async()=>{await open(p.id);setReply("");setReplyConsent(false);})}><strong>{p.title}</strong><small>{p.display_name} · {p.votes} votes · {p.reply_count} replies</small></button>)}
   {!list.length&&!busy&&<p>{model?"No published model cards.":"No published discussions."}</p>}
   <h2>{model?"Publish a model card":"Start a discussion"}</h2>
   <form onSubmit={e=>{e.preventDefault();void action(async()=>{
    const data={title,body,display_name:name,publish_confirmed:confirmed,...(model?{artifact_url:url,revision,license}:{})};
    const created=await api<Publication>("","POST",data);await refresh();await open(created.id);setTitle("");setBody("");setConfirmed(false);setUrl("");setRevision("");setLicense("");setMessage("Publication saved.");
   });}}>
    <label>Display name<input required maxLength={60} value={name} onChange={e=>setName(e.target.value)}/></label>
    <label>{model?"Model name":"Discussion title"}<input required maxLength={120} value={title} onChange={e=>setTitle(e.target.value)}/></label>
    <label>{model?"Model description and limitations":"Discussion message"}<textarea required maxLength={8000} value={body} onChange={e=>setBody(e.target.value)}/></label>
    {model&&<><label>Artifact HTTPS URL<input type="url" required maxLength={1000} value={url} onChange={e=>setUrl(e.target.value)}/></label><label>Artifact revision<input required maxLength={120} value={revision} onChange={e=>setRevision(e.target.value)}/></label><label>Artifact license<input required maxLength={200} value={license} onChange={e=>setLicense(e.target.value)}/></label></>}
    <label className="lab-check"><input type="checkbox" required checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>Publish my display name and content to all authenticated accounts. I have authority to share it and have removed personal or confidential data.</label>
    <button className="lab-primary" disabled={busy||!confirmed}>{model?"Publish model card":"Publish discussion"}</button>
   </form>
  </div>
  <div className="lab-panel"><h2>{model?"Model card":"Discussion details"}</h2>{selected?<><h3>{selected.title}</h3><p className="lab-publication-body">{selected.body}</p><p>Published by {selected.display_name}</p>
   {model&&<dl><dt>Artifact URL (contributor supplied)</dt><dd className="lab-publication-body">{selected.artifact_url}</dd><dt>Revision</dt><dd>{selected.revision}</dd><dt>License assertion</dt><dd>{selected.license}</dd></dl>}
   <div className="lab-actions"><span>{selected.votes} votes</span>{!selected.is_owner&&<button disabled={busy} aria-pressed={selected.voted} onClick={()=>void action(async()=>{await api("/"+selected.id+"/vote","POST",{active:!selected.voted});await open(selected.id);await refresh();})}>{selected.voted?"Remove vote":"Upvote"}</button>}
   {selected.is_owner&&<button className="lab-danger" disabled={busy} onClick={()=>{if(confirm("Delete this publication, its replies and votes?"))void action(async()=>{await api("/"+selected.id,"DELETE");setSelected(null);await refresh();setMessage("Publication deleted.");});}}>Delete publication</button>}</div>
   <h3>Replies ({selected.reply_count})</h3>{selected.replies?.map(r=><article className="lab-reply" key={r.id}><strong>{r.display_name}</strong><p className="lab-publication-body">{r.body}</p>{r.is_owner&&<button disabled={busy} className="lab-danger" onClick={()=>void action(async()=>{await api("/"+selected.id+"/replies/"+r.id,"DELETE");await open(selected.id);await refresh();})}>Delete reply</button>}</article>)}
   <form onSubmit={e=>{e.preventDefault();void action(async()=>{await api("/"+selected.id+"/replies","POST",{body:reply,display_name:replyName,publish_confirmed:replyConsent});setReply("");setReplyConsent(false);await open(selected.id);await refresh();setMessage("Reply published.");});}}>
    <label>Reply display name<input required maxLength={60} value={replyName} onChange={e=>setReplyName(e.target.value)}/></label><label>Reply message<textarea required maxLength={4000} value={reply} onChange={e=>setReply(e.target.value)}/></label><label className="lab-check"><input type="checkbox" required checked={replyConsent} onChange={e=>setReplyConsent(e.target.checked)}/>Share this reply with authenticated accounts.</label><button className="lab-primary" disabled={!replyConsent||busy}>Publish reply</button>
   </form></>:<p>Select a published record.</p>}</div>
 </div></>;
}
