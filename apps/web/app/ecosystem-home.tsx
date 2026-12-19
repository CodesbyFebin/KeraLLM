"use client";
import {useEffect,useState} from "react";

const studio="/studio/index.html";
const modules=[
 {name:"KeraChat",label:"Chat",desc:"Chat in Malayalam & Manglish",href:studio+"#chat",icon:"message-square"},
 {name:"KeraVoice",label:"Voice",desc:"Speak & listen",href:studio+"#voice",icon:"mic"},
 {name:"KeraLearn",label:"Learn",desc:"Learn Malayalam",href:"/studio/learn/index.html",icon:"book-open"},
 {name:"KeraCreate",label:"Create",desc:"Creative text & media workflows",href:studio+"#create",icon:"sparkles"},
 {name:"KeraAgents",label:"Agents",desc:"AI agents & workflows",href:studio+"#cowork",icon:"bot"},
 {name:"KeraData",label:"Data",desc:"Datasets & corpus",href:studio+"#data",icon:"database"},
 {name:"KeraLab",label:"Lab",desc:"Notebooks & experiments",href:"/lab",icon:"flask-conical"},
 {name:"KeraTrain",label:"Train",desc:"Training evidence & configurations",href:studio+"#train",icon:"cpu"},
 {name:"KeraBench",label:"Bench",desc:"Benchmarks & task results",href:studio+"#bench",icon:"gauge"},
 {name:"KeraHub",label:"Hub",desc:"Models & upstream catalog",href:studio+"#models",icon:"globe"},
 {name:"KeraDocs",label:"Docs",desc:"Guides, tutorials & API reference",href:"/studio/docs/index.html",icon:"file-text"},
 {name:"Cowork",label:"Cowork",desc:"Projects, skills and scheduled local work",href:studio+"#cowork",icon:"layout-grid"},
 {name:"Sarvam API",label:"Sarvam API",desc:"Authenticated Malayalam inference",href:studio+"#sarvam",icon:"bot"},
 {name:"Voice Agents",label:"Voice agents",desc:"Transcription, chat and speech pipeline",href:studio+"#sarvam",icon:"audio-lines"},
 {name:"Content Studio",label:"Content Studio",desc:"Malayalam creative prompts and media workflows",href:studio+"#create",icon:"sparkles"},
 {name:"Document AI",label:"Document AI",desc:"Local multilingual document retrieval and citations",href:studio+"#document",icon:"file-text"},
 {name:"Code",label:"Code",desc:"On-device CPython WebAssembly notebooks",href:studio+"#lab",icon:"code"},
 {name:"Token Factory",label:"Token Factory",desc:"Actual token counts and tokenizer fertility",href:studio+"#token",icon:"calculator"},
 {name:"KeraTools",label:"Tools",desc:"Local language tools and Kerala district explorer",href:studio+"#tools",icon:"wrench"},
 {name:"KeraWave",label:"KeraWave",desc:"Privacy and accessibility workflows",href:studio+"#wave2",icon:"shield"},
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
 const core=filtered.filter(m=>modules.indexOf(m)<8),secondary=filtered.filter(m=>modules.indexOf(m)>=8);
 const renderCard=(m:typeof modules[number])=><a className="eco-module" href={m.href} key={m.name}><img className="eco-module-symbol" src={"/studio/brand/icons/"+m.icon+".svg"} alt=""/><div><h3>{m.name}</h3><p>{m.desc}</p></div><span className="eco-arrow" aria-hidden="true">→</span></a>;
 return <div className="ecosystem-layout">
   <aside className="ecosystem-sidebar">
     <a className="ecosystem-brand" href="/" aria-label="KeraLLM home"><img className="ecosystem-mark" src="/studio/brand/logo.svg" alt=""/><span><strong>KeraLLM</strong><small lang="ml">മലയാളം AI</small></span></a>
     <nav aria-label="Ecosystem navigation"><a className="eco-active" aria-current="page" href="/"><img src="/studio/brand/icons/house.svg" alt=""/> Home</a>{modules.slice(0,11).map(m=><a key={m.name} href={m.href}><img src={"/studio/brand/icons/"+m.icon+".svg"} alt=""/> {m.label}</a>)}</nav>
     <div className="eco-storage"><strong><i/> Browser storage</strong><small>{storage?size(storage.usage)+" / "+size(storage.quota):storageChecked?"Estimate unavailable":"Checking…"}</small>{storage&&storage.quota>0&&<progress value={Math.min(storage.usage,storage.quota)} max={storage.quota} aria-label="Estimated origin storage used"/>}</div>
     <a className="eco-cloud" href="/cloud">Cloud workspace →</a>
   </aside>
   <main className="ecosystem-main">
     <div className="eco-content">
       <div className="eco-intro">
         <div><h1><span lang="ml">കേരളഎൽഎൽഎം</span> <b>KeraLLM</b></h1><p className="eco-subtitle">Malayalam AI Ecosystem</p><p>Chat · Voice · Learn · Create · Build — <span lang="ml">എല്ലാം മലയാളത്തിൽ</span></p></div>
         <div className="eco-intro-actions"><span className="eco-status" role="status"><i/>{pwa.startsWith("Offline Studio shell ready")?"Offline Studio shell ready":pwa}</span><a className="eco-tour-link" href="/studio/tour/index.html">▶ Ecosystem tour</a></div>
       </div>
       <label className="eco-search"><span aria-hidden="true">⌕</span><input type="search" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search modules, tools and workflows" aria-label="Search KeraLLM modules"/></label>
       <section aria-label="Core modules" className="eco-catalog"><div className="eco-module-grid">{core.map(renderCard)}</div>{!core.length&&!secondary.length&&<p>No modules match your search.</p>}</section>
       {!query.trim()&&<section className="eco-vision"><span className="eco-vision-motif" lang="ml" aria-hidden="true">ക</span><div><h2>Our Vision</h2><p lang="ml">എല്ലാ മലയാളികൾക്കും AI</p><span>AI for every Malayali</span></div><div className="eco-kpis"><div><strong>321</strong><small>Corpus documents</small></div><div><strong>78</strong><small>Script items with audio</small></div><a href={studio+"#data"}>View data evidence →</a></div></section>}
       <section className="eco-catalog"><div className="eco-catalog-title"><h2>Build & explore</h2></div><div className="eco-module-grid">{secondary.map(renderCard)}</div></section>
       <section className="eco-engines" aria-label="Browser engine capabilities"><h2>Local & hybrid inference</h2><p>Browser capabilities, not loaded model status. KeraLLM is the workspace; no production KeraLLM chat checkpoint has been released.</p><div className="eco-engine-grid">{caps.length?caps.map(c=><div className="eco-engine" key={c.name}><div><strong>{c.name}</strong><small>{c.kind}</small></div><span>{c.status}</span></div>):<p>Checking this browser…</p>}</div><p>{pwa}</p><div className="eco-actions"><a className="eco-primary" href={studio+"#chat"}>Open KeraChat →</a><a className="eco-outline" href="/lab">Open KeraLab</a>{installEvent&&<button className="eco-install" onClick={()=>{void installEvent.prompt();setInstallEvent(null);}}>Install KeraLLM</button>}</div><p>Model downloads and cloud access require consent; installed app files remain available offline.</p></section>
     </div>
   </main>
 </div>;
}
