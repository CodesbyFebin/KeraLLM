"use client";
import {useEffect,useState} from "react";

const studio="/studio/index.html";
const modules=[
 {name:"Cowork",desc:"Projects, skills, prompts, agents and scheduled local work",href:studio+"#cowork",symbol:"▣"},
 {name:"Sarvam API",desc:"Authenticated Malayalam cloud inference and speech",href:studio+"#sarvam",symbol:"⌘"},
 {name:"Voice Agents",desc:"Real transcription, chat and speech pipeline",href:studio+"#sarvam",symbol:"◉"},
 {name:"Content Studio",desc:"Malayalam creative workflows using real chat engines",href:studio+"#create",symbol:"✳"},
 {name:"Document AI",desc:"Local multilingual document retrieval and citations",href:studio+"#document",symbol:"▤"},
 {name:"Code",desc:"On-device CPython WebAssembly notebooks",href:studio+"#lab",symbol:"⊞"},
 {name:"Token Factory",desc:"Measure actual model tokens and tokenizer fertility",href:studio+"#token",symbol:"△"},
 {name:"KeraChat",desc:"Browser inference, conversations and local RAG",href:studio+"#chat",symbol:"◫"},
 {name:"KeraVoice",desc:"Malayalam dictation and locally installed speech voices",href:studio+"#voice",symbol:"◉"},
 {name:"KeraCreate",desc:"Prepare prompts for creative Malayalam content",href:studio+"#create",symbol:"✳"},
 {name:"KeraAgents",desc:"Authenticated cloud tools and MCP-backed workflows",href:"/cloud",symbol:"⌘"},
 {name:"KeraHub",desc:"Authenticated models and discussions in KeraLab",href:"/lab",symbol:"◇"},
 {name:"KeraData",desc:"Dataset provenance, local corrections and seed inventory",href:studio+"#data",symbol:"▤"},
 {name:"KeraTrain",desc:"Actual training evidence and proposed release gates",href:studio+"#train",symbol:"△"},
 {name:"KeraBench",desc:"Measured fixture results and benchmark tasks",href:studio+"#bench",symbol:"◴"},
 {name:"KeraLearn",desc:"Offline Malayalam letters, vocabulary and practice",href:studio+"#learn",symbol:"▧"},
 {name:"KeraLab",desc:"Private datasets, Python notebooks and competitions",href:"/lab",symbol:"⊞"},
 {name:"KeraTools",desc:"Local language tools and Kerala district explorer",href:studio+"#tools",symbol:"⚒"},
 {name:"KeraWave",desc:"Local-first privacy and accessibility workflows",href:studio+"#wave2",symbol:"∿"},
];
type Cap={name:string;kind:string;status:string};
const size=(n:number)=>new Intl.NumberFormat("en-IN",{maximumFractionDigits:1}).format(n/(1024**2))+" MiB";
export default function EcosystemHome(){
 const [installEvent,setInstallEvent]=useState<(Event & {prompt:()=>Promise<void>})|null>(null),[pwa,setPwa]=useState("Preparing offline Studio…");
 const [query,setQuery]=useState(""),[caps,setCaps]=useState<Cap[]>([]),[storage,setStorage]=useState<{usage:number;quota:number}|null>(null),[storageChecked,setStorageChecked]=useState(false);
 useEffect(()=>{
  const nav=navigator as Navigator & {gpu?:unknown};
  const globals=globalThis as typeof globalThis & {LanguageModel?:unknown};
  setCaps([
   {name:"WebLLM",kind:"WebGPU chat",status:nav.gpu?"WebGPU API exposed":"WebGPU not exposed"},
   {name:"Transformers.js",kind:"ONNX / WebAssembly",status:typeof WebAssembly!=="undefined"?"WASM available":"WASM unavailable"},
   {name:"wllama",kind:"Local GGUF weights",status:typeof WebAssembly!=="undefined"?"WASM available":"WASM unavailable"},
   {name:"Chrome Prompt API",kind:"Browser utility",status:globals.LanguageModel?"API exposed":"API not exposed"},
   {name:"KeraLLM gateway",kind:"Cloud / MCP",status:"Connect to check"},
  ]);
  let alive=true;
  const install=(event:Event)=>{event.preventDefault();setInstallEvent(event as Event & {prompt:()=>Promise<void>});};
  const installed=()=>{setInstallEvent(null);setPwa("Installed · offline Studio available");};
  window.addEventListener("beforeinstallprompt",install);window.addEventListener("appinstalled",installed);
  if("serviceWorker" in navigator){
   void navigator.serviceWorker.register("/kerallm-sw.js",{scope:"/"}).then(()=>navigator.serviceWorker.ready).then(()=>{if(alive)setPwa("Offline Studio shell ready · model files require download or import");}).catch(()=>{if(alive)setPwa("Offline installation unavailable in this browser");});
  }else setPwa("Offline installation unavailable in this browser");

  if(navigator.storage?.estimate){void navigator.storage.estimate().then(r=>{if(alive&&Number.isFinite(r.usage)&&Number.isFinite(r.quota))setStorage({usage:r.usage!,quota:r.quota!});}).catch(()=>{}).finally(()=>{if(alive)setStorageChecked(true);});}else setStorageChecked(true);
  return()=>{alive=false;window.removeEventListener("beforeinstallprompt",install);window.removeEventListener("appinstalled",installed);};
 },[]);
 const filtered=modules.filter(m=>(m.name+" "+m.desc).toLowerCase().includes(query.toLowerCase().trim()));
 return <div className="ecosystem-layout">
  <aside className="ecosystem-sidebar"><a className="ecosystem-brand" href="/"><span lang="ml" className="ecosystem-mark">ക</span><span><strong>KeraLLM</strong><small lang="ml">കേരളത്തിന്റെ ഭാഷാ മോഡൽ</small><small>Ecosystem + KeraLab</small></span></a>
   <a className="eco-create" href={studio+"#create"}>＋ Create New</a>
   <nav aria-label="Ecosystem navigation"><span className="eco-nav-label">KeraLLM ecosystem</span><a className="eco-active" aria-current="page" href="/">◎ Ecosystem Home</a>{modules.map(m=><a key={m.name} href={m.href}><span aria-hidden="true">{m.symbol}</span> {m.name}</a>)}</nav>
   <div className="eco-storage"><strong>Browser storage</strong><small>{storage?size(storage.usage)+" / "+size(storage.quota):storageChecked?"Estimate unavailable":"Checking…"}</small>{storage&&storage.quota>0&&<progress value={Math.min(storage.usage,storage.quota)} max={storage.quota} aria-label="Estimated origin storage used"/>}<small>Actual origin estimate, not a storage plan</small></div>
  </aside>
  <main className="ecosystem-main"><header className="eco-header"><label className="eco-search"><span aria-hidden="true">⌕</span><input type="search" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search KeraLLM modules…" aria-label="Search KeraLLM modules"/></label><a className="eco-primary" href={studio+"#create"}>＋ Create</a><a className="eco-cloud" href="/cloud">Cloud workspace</a></header>
   <div className="eco-content"><section className="eco-hero"><div className="eco-intro"><p className="eco-eyebrow">KeraLLM ecosystem</p><h1><span lang="ml">മലയാളത്തിന്റെ സ്വന്തം AI</span> KeraLLM</h1><p>Malayalam-first AI — chat, voice, creation, learning, data, training and the KeraLab workspace. Choose local inference or your configured cloud provider.</p><div className="eco-actions"><a className="eco-primary" href={studio+"#chat"}>Open KeraChat</a><a className="eco-outline" href="/lab">Open KeraLab workspace →</a></div></div>
     <section className="eco-engines" aria-label="Browser engine capabilities"><h2>Inference engines</h2><p>Browser capabilities, not loaded model status.</p>{caps.length?caps.map(c=><div className="eco-engine" key={c.name}><div><strong>{c.name}</strong><small>{c.kind}</small></div><span>{c.status}</span></div>):<p>Checking this browser…</p>}<p>Models require compatible hardware and consent before download. Hybrid requires explicit cloud consent; offline uses local engines.</p><p role="status">{pwa}</p>{installEvent?<button className="eco-install" onClick={()=>{void installEvent.prompt();setInstallEvent(null);}}>Install KeraLLM</button>:<p>Install from your browser menu or Add to Home Screen on mobile.</p>}</section>
   </section>
   <section className="eco-catalog"><div className="eco-catalog-title"><h2>Explore KeraLLM</h2><span>{filtered.length} modules</span></div><div className="eco-module-grid">{filtered.map(m=><a className="eco-module" href={m.href} key={m.name}><span className="eco-module-symbol" aria-hidden="true">{m.symbol}</span><div><h3>{m.name}</h3><p>{m.desc}</p></div><span aria-hidden="true">→</span></a>)}</div>{!filtered.length&&<p>No modules match your search.</p>}</section>
   </div>
  </main>
 </div>;
}
