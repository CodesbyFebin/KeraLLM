"use client";
import {useState,useEffect,useRef,useCallback} from "react";
import Link from "next/link";
import {events} from "../lib/stream.mjs";

type Mode="chat"|"voice"|"settings";
type Session={id:string;title:string};
type Message={id?:string;role:"user"|"assistant";content:string;events?:Event[]};
type Media={id:string;kind:"image"|"audio"|"video";state:string;url?:string};
type Caps={text:boolean;voice:boolean;tools:string[];scope:string};
type Event={type:string;text?:string;message?:string;message_id?:string;result?:Media|{results?:{title?:string;url?:string;snippet?:string}[];error?:string}};
async function fail(response:Response){
  if(response.ok)return;
  let message=await response.text();
  try{message=JSON.parse(message).detail||message;}catch{}
  throw Error(message||`HTTP ${response.status}`);
}
const errors=(e:unknown)=>e instanceof Error?e.message:"Request failed";

function MediaCard({item,token}:{item:Media;token:string}){
  const [state,setState]=useState(item.state);
  const [src,setSrc]=useState("");
  const [err,setErr]=useState("");
  useEffect(()=>{
    let stopped=false;let object="";let timer:ReturnType<typeof setTimeout>;
    const controller=new AbortController();
    const headers={authorization:"Bearer "+token};
    const load=async()=>{
      try{
        const status=await fetch("/api/media/"+item.id,{headers,signal:controller.signal});await fail(status);
        const data=await status.json();if(stopped)return;
        setState(data.state);
        if(data.state==="completed"){
          const r=await fetch("/api/media/"+item.id+"/content",{headers,signal:controller.signal});await fail(r);
          const blob=await r.blob();if(stopped)return;
          object=URL.createObjectURL(blob);setSrc(object);
        }else if(["queued","running"].includes(data.state)){timer=setTimeout(load,3000);}
      }catch(e){if(!stopped)setErr(errors(e));}
    };void load();
    return()=>{stopped=true;controller.abort();clearTimeout(timer);if(object)URL.revokeObjectURL(object);};
  },[item.id,token]);
  return <div className="media"><div className="eyebrow">{item.kind} · {state}</div>
    {err&&<p role="alert">{err}</p>}
    {src&&(item.kind==="image"?<img src={src} alt="Generated image" />:item.kind==="audio"?<audio controls src={src}/>:<video controls src={src}/>)}
    {state==="failed"&&<p>Generation failed.</p>}
    {src&&<a href={src} download={item.id+(item.kind==="image"?".png":item.kind==="video"?".mp4":".wav")}>Save file</a>}
  </div>;
}

export default function Workspace({initialMode}:{initialMode:Mode}){
  const [token,setToken]=useState("");
  const [inputToken,setInputToken]=useState("");
  const [connected,setConnected]=useState(false);
  const [caps,setCaps]=useState<Caps|null>(null);
  const [sessions,setSessions]=useState<Session[]>([]);
  const [selected,setSelected]=useState<string|null>(null);
  const [messages,setMessages]=useState<Message[]>([]);
  const [prompt,setPrompt]=useState("");
  const [active,setActive]=useState(false);
  const [error,setError]=useState("");
  const [media,setMedia]=useState<Media[]>([]);
  const [toolOutput,setToolOutput]=useState<string[]>([]);
  const [mode,setMode]=useState<"chat"|"image"|"video"|"speech">("chat");
  const [recording,setRecording]=useState(false);
  const [transcript,setTranscript]=useState("");
  const [voiceAnswer,setVoiceAnswer]=useState("");
  const [feedback,setFeedback]=useState<{id:string;rating:1|-1}|null>(null);
  const [category,setCategory]=useState("");
  const [note,setNote]=useState("");
  const [savedFeedback,setSavedFeedback]=useState<string[]>([]);
  const abort=useRef<AbortController|null>(null);
  const recorder=useRef<MediaRecorder|null>(null);
  const microphone=useRef<MediaStream|null>(null);
  const bottom=useRef<HTMLDivElement|null>(null);
  const request=useCallback(async(path:string,opts:RequestInit={})=>{
    return fetch("/api/"+path,{...opts,headers:{authorization:"Bearer "+token,...opts.headers}});
  },[token]);
  const refresh=useCallback(async()=>{
    const r=await request("sessions");await fail(r);setSessions(await r.json());
  },[request]);
  useEffect(()=>{
    const value=sessionStorage.getItem("kerallm-token");if(value)setToken(value);
  },[]);
  useEffect(()=>{
    if(!token)return;
    let alive=true;
    (async()=>{try{
      const r=await request("capabilities");await fail(r);
      const result=await r.json();if(!alive)return;setCaps(result);
      await refresh();if(alive)setConnected(true);
    }catch(e){if(alive){setError(errors(e));setConnected(false);}}})();
    return()=>{alive=false;};
  },[token,request,refresh]);
  useEffect(()=>{bottom.current?.scrollIntoView({block:"end",behavior:"smooth"});},[messages,media]);
  useEffect(()=>()=>{abort.current?.abort();microphone.current?.getTracks().forEach(t=>t.stop());},[]);
  const connect=()=>{setError("");const v=inputToken.trim();sessionStorage.setItem("kerallm-token",v);setToken(v);setInputToken("");};
  function disconnect(){abort.current?.abort();microphone.current?.getTracks().forEach(t=>t.stop());sessionStorage.removeItem("kerallm-token");setToken("");setConnected(false);setCaps(null);setSessions([]);setSelected(null);setMessages([]);setMedia([]);setToolOutput([]);setTranscript("");setVoiceAnswer("");setFeedback(null);}
  async function openSession(id:string){
    setError("");try{const r=await request("sessions/"+id);await fail(r);const rows=await r.json() as Message[];setMessages(rows);setSelected(id);
      const restored=rows.flatMap(m=>m.events||[]).map(e=>e.result).filter(Boolean);
      setMedia(restored.filter((x):x is Media=>!!x&&"id" in x));
      setToolOutput(restored.filter(x=>x&&!("id" in x)).map(x=>JSON.stringify(x,null,2)));}
    catch(e){setError(errors(e));}
  }
  function newChat(){setSelected(null);setMessages([]);setMedia([]);setToolOutput([]);setError("");}
  async function removeSession(id:string){try{const r=await request("sessions/"+id,{method:"DELETE"});await fail(r);if(selected===id)newChat();await refresh();}catch(e){setError(errors(e));}}
  async function send(){
    const text=prompt.trim();if(!text||active)return;
    setError("");setPrompt("");setActive(true);
    const ctrl=new AbortController();abort.current=ctrl;
    try{
      if(mode!=="chat"){
        const r=await request(mode,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({prompt:text}),signal:ctrl.signal});
        await fail(r);const item=await r.json() as Media;setMedia(v=>[...v,item]);
        return;
      }
      let sid=selected;
      if(!sid){
        const r=await request("sessions",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({title:text.slice(0,80)}),signal:ctrl.signal});
        await fail(r);sid=(await r.json()).id;setSelected(sid);await refresh();
      }
      setMessages(v=>[...v,{role:"user",content:text},{role:"assistant",content:""}]);
      const r=await request("chat",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({session_id:sid,prompt:text}),signal:ctrl.signal});
      await fail(r);if(!r.body)throw Error("Missing response stream");
      let finished=false;
      for await(const e of events(r.body) as AsyncGenerator<Event>){
        if(e.type==="token")setMessages(v=>v.map((m,i)=>i===v.length-1?{...m,content:m.content+(e.text||"")}:m));
        if(e.type==="tool"&&e.result){
          if("id" in e.result){const item=e.result;setMedia(v=>[...v,item]);}
          else setToolOutput(v=>[...v,JSON.stringify(e.result,null,2)]);
        }
        if(e.type==="error")throw Error(e.message);
        if(e.type==="done"){finished=true;setMessages(v=>v.map((m,i)=>i===v.length-1?{...m,id:e.message_id}:m));}
      }
      if(!finished)throw Error("Stream ended without completion");
    }catch(e){setError(ctrl.signal.aborted?"Request stopped. Uncommitted text is not saved.":errors(e));}
    finally{setActive(false);abort.current=null;}
  }
  async function voiceFile(file:Blob){
    setActive(true);setError("");
    const ctrl=new AbortController();abort.current=ctrl;
    try{
      const form=new FormData();form.append("file",file,"recording");
      const r=await request("voice",{method:"POST",body:form,signal:ctrl.signal});await fail(r);
      const result=await r.json();setTranscript(result.transcript);setVoiceAnswer(result.answer);setMedia(v=>[...v,result.media]);
    }catch(e){setError(errors(e));}finally{setActive(false);abort.current=null;}
  }
  async function startRecording(){
    setError("");
    try{
      const stream=await navigator.mediaDevices.getUserMedia({audio:true});
      microphone.current=stream;
      const chunks:Blob[]=[];
      const rec=new MediaRecorder(stream);recorder.current=rec;
      rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
      rec.onstop=()=>{stream.getTracks().forEach(t=>t.stop());microphone.current=null;setRecording(false);void voiceFile(new Blob(chunks,{type:rec.mimeType}));};
      rec.start();setRecording(true);
      setTimeout(()=>{if(rec.state==="recording")rec.stop();},60000);
    }catch(e){microphone.current?.getTracks().forEach(t=>t.stop());setError(errors(e));}
  }
  async function submitFeedback(){
    if(!feedback)return;
    try{const r=await request("feedback",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({message_id:feedback.id,rating:feedback.rating,category,note})});await fail(r);setSavedFeedback(v=>[...v,feedback.id]);setFeedback(null);setCategory("");setNote("");}
    catch(e){setError(errors(e));}
  }
  return <div className="workspace">
    <aside className="sidebar">
      <div className="brand"><span className="mark">ക</span><div>KeraLLM<small>മലയാളത്തിന്റെ AI</small></div></div>
      <button className="new" onClick={newChat} disabled={active}>＋ New conversation</button>
      <nav><Link className={initialMode==="chat"?"chosen":""} href="/cloud">◈ Chat studio</Link><Link className={initialMode==="voice"?"chosen":""} href="/voice">♬ Voice studio</Link><Link className={initialMode==="settings"?"chosen":""} href="/settings">⚙ Settings</Link></nav>
      <div className="section-label">CONVERSATIONS</div>
      <div className="history">{sessions.map(s=><div className={"history-item "+(s.id===selected?"selected":"")} key={s.id}><button disabled={active} onClick={()=>void openSession(s.id)}>{s.title}</button><button className="delete" title="Delete conversation" disabled={active} onClick={()=>void removeSession(s.id)}>×</button></div>)}</div>
      <div className="sidebar-foot"><span className={"dot "+(connected?"ready":"")}/>{connected?"Gateway connected":"Not connected"}</div>
    </aside>
    <main>
      <header><div><span className="eyebrow">KERALLM WORKSPACE</span><h1>{initialMode==="voice"?"Voice studio":initialMode==="settings"?"Settings":"Chat studio"}</h1></div><span className="pill">മലയാളം · English</span></header>
      {!connected?<section className="connect"><div className="hero-mark">ക</div><h2>നമസ്കാരം.</h2><p>Connect to your KeraLLM gateway to start a conversation.</p><form onSubmit={e=>{e.preventDefault();connect();}}><label htmlFor="token">Gateway access token</label><input id="token" type="password" autoComplete="off" value={inputToken} onChange={e=>setInputToken(e.target.value)} placeholder="Enter your access token" required/><button className="primary">Connect</button></form>{error&&<p role="alert" className="error">{error}</p>}</section>:
      <><div className="body">
        {initialMode==="settings"?<section className="settings"><h2>Gateway configuration</h2><p>Configured capabilities are not proof of provider availability.</p><dl><dt>Text inference</dt><dd>{caps?.text?"Configured":"Not configured"}</dd><dt>Voice pipeline</dt><dd>{caps?.voice?"Configured":"Not configured"}</dd><dt>Tools</dt><dd>{caps?.tools.join(", ")||"None configured"}</dd></dl><button onClick={disconnect}>Disconnect & clear token</button></section>:
        initialMode==="voice"?<section className="voice"><div className="hero-mark">♬</div><h2>സംസാരിക്കാം</h2><p>Record a Malayalam utterance. KeraLLM transcribes, answers and generates speech.</p><button className="primary" disabled={active||!caps?.voice} onClick={()=>recording?recorder.current?.stop():void startRecording()}>{recording?"■ Stop recording":"● Record voice"}</button><label className="upload">Or choose an audio file<input disabled={active||recording||!caps?.voice} type="file" accept="audio/*" onChange={e=>{const f=e.target.files?.[0];if(f)void voiceFile(f);}}/></label>{transcript&&<><h3>Transcript</h3><p>{transcript}</p><h3>KeraLLM</h3><p>{voiceAnswer}</p></>}</section>:
        <>{messages.length===0&&<section className="welcome"><div className="hero-mark">ക</div><h2>നമസ്കാരം, എങ്ങനെ സഹായിക്കാം?</h2><p>Your space for Malayalam-first intelligence.</p><div className="suggestions">{["കേരളത്തെ കുറിച്ച് പറയൂ","Explain a concept in Malayalam","Write a short story in Malayalam"].map(s=><button key={s} onClick={()=>setPrompt(s)}>{s}<span>↗</span></button>)}</div></section>}
        <div className="messages">{messages.map((m,i)=><article key={i} className={"message "+m.role}><div className="eyebrow">{m.role==="assistant"?"KeraLLM":"You"}</div><p>{m.content||"…"}</p>{m.role==="assistant"&&m.id&&<div className="feedback">{savedFeedback.includes(m.id)?<small>Feedback saved</small>:<><button onClick={()=>setFeedback({id:m.id!,rating:1})} aria-label="Helpful">👍</button><button onClick={()=>setFeedback({id:m.id!,rating:-1})} aria-label="Not helpful">👎</button></>}</div>}</article>)}</div></>}
        {feedback&&<div className="feedback-form"><h3>Share feedback</h3><select value={category} onChange={e=>setCategory(e.target.value)}><option value="">Choose a category</option><option>Accuracy</option><option>Language</option><option>Safety</option><option>Other</option></select><textarea placeholder="Optional details" value={note} onChange={e=>setNote(e.target.value)}/><button className="primary" onClick={()=>void submitFeedback()}>Save feedback</button><button onClick={()=>setFeedback(null)}>Cancel</button></div>}
        {toolOutput.map((x,i)=><pre className="tool" key={i}>{x}</pre>)}
        {media.map(m=><MediaCard key={m.id} item={m} token={token}/>)}
        {error&&<p className="error" role="alert">{error}</p>}{active&&<p aria-live="polite" className="working">Working on your request…</p>}<div ref={bottom}/>
      </div>
      {initialMode==="chat"&&<footer><form className="composer" onSubmit={e=>{e.preventDefault();void send();}}><div className="modes">{(["chat","image","video","speech"] as const).map(m=><button type="button" className={mode===m?"active-mode":""} key={m} onClick={()=>setMode(m)} disabled={active||(m==="chat"?!caps?.text:!caps?.tools.includes("generate_"+m))}>{m}</button>)}</div><textarea aria-label="Message" value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="എന്തും ചോദിക്കൂ… / Ask anything" rows={2}/><div className="composer-bottom"><span>KeraLLM may make mistakes.</span>{active?<button type="button" onClick={()=>abort.current?.abort()}>Stop</button>:<button className="primary" disabled={!prompt.trim()||(mode==="chat"?!caps?.text:!caps?.tools.includes("generate_"+mode))}>Send ↑</button>}</div></form></footer>}
      {initialMode==="voice"&&active&&<footer><button onClick={()=>abort.current?.abort()}>Stop request</button></footer>}</>}
    </main>
  </div>;
}
