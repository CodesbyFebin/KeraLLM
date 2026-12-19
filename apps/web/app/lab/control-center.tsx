"use client";
import {useEffect,useState} from "react";
import registry from "../../../../docs/roadmap/feature-registry.json";
import checklist from "./control-checklist.json";

const key="kerallm-control-readiness-v1";
const validIds=new Set(checklist.flatMap(group=>group.items.map((_,i)=>group.id+":"+i)));
function parseChecked(raw:string|null):string[]{
  try{const value=JSON.parse(raw||"[]");return Array.isArray(value)?[...new Set(value.filter((id):id is string=>typeof id==="string"&&validIds.has(id)))]:[];}catch{return [];}
}
const shortcuts=[
  ["Overview","Workspace"],["Datasets","Private datasets"],["Notebooks","Python/WASM notebooks"],["Competitions","Measured challenges"],
  ["Discussions","Community threads"],["Models","Contributor model cards"],["Roadmap","100-feature registry"],
] as const;
type Destination=typeof shortcuts[number][0];
export default function ControlCenter({go,connected,counts}:{go:(view:Destination)=>void;connected:boolean;counts:{datasets:number;notebooks:number;competitions:number}}){
  const [checked,setChecked]=useState<string[]>([]),[ready,setReady]=useState(false),[message,setMessage]=useState(""),[query,setQuery]=useState("");
  useEffect(()=>{try{setChecked(parseChecked(localStorage.getItem(key)));setReady(true);}catch{setMessage("Local storage unavailable; checklist cannot be saved.");}},[]);
  function save(next:string[]){try{localStorage.setItem(key,JSON.stringify(next));setChecked(next);setMessage("Local checklist saved.");}catch{setMessage("Save failed. Previous checklist retained.");}}
  function reset(){try{localStorage.removeItem(key);setChecked([]);setMessage("Local checklist cleared.");}catch{setMessage("Clear failed.");}}
  function exportChecklist(){const url=URL.createObjectURL(new Blob([JSON.stringify({schema:1,kind:"self-reported-planning-checklist",checked:checklist.map(g=>({group:g.title,items:g.items.map((label,i)=>({label,checked:checked.includes(g.id+":"+i)}))}))},null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="kerallm-readiness.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  const status=registry.features.reduce<Record<string,number>>((a,f)=>{a[f.audit.status]=(a[f.audit.status]||0)+1;return a;},{});
  return <><section className="lab-panel"><h2>Master dashboard</h2><p>Actual counts loaded from this workspace only. No fabricated activity or model scores.</p>
    {connected?<div className="lab-grid"><button className="lab-stat" onClick={()=>go("Datasets")}><span>My datasets</span><strong>{counts.datasets}</strong></button><button className="lab-stat" onClick={()=>go("Notebooks")}><span>My notebooks</span><strong>{counts.notebooks}</strong></button><button className="lab-stat" onClick={()=>go("Competitions")}><span>Visible challenges</span><strong>{counts.competitions}</strong></button></div>:<p>Connect to view authenticated workspace counts.</p>}
    <div className="lab-counts">{Object.entries(status).map(([name,n])=><span className="lab-chip" key={name}>{n} {name}</span>)}</div>
    <h3>Find a workspace module</h3><label>Search workspace modules<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Notebooks, roadmap…"/></label>
    <div className="lab-actions">{shortcuts.filter(s=>s.join(" ").toLowerCase().includes(query.toLowerCase())).map(s=><button key={s[0]} onClick={()=>go(s[0])}>{s[0]}</button>)}<a href="/studio/index.html">Browser Studio</a></div>
  </section><section className="lab-panel"><h2>Legal &amp; incorporation readiness</h2>
    <p>Imported planning checklist, not legal advice or an assertion of compliance. Review each item with qualified counsel and independently verify eligibility, laws, licences and deadlines before acting. Checkmarks are self-reported, stored only in this browser; no files, personal data or evidence are uploaded.</p>
    <p>{checked.length} of {validIds.size} self-reported items checked</p><div className="lab-actions"><button onClick={exportChecklist} disabled={!ready}>Export checklist</button><button onClick={reset} disabled={!ready}>Clear checklist</button></div><p role="status">{message}</p></section>
    <div className="lab-control-grid">{checklist.map(g=><section className="lab-panel" key={g.id}><h3>{g.title}</h3>{g.items.map((label,i)=>{const id=g.id+":"+i;return <label className="lab-check" key={id}><input type="checkbox" disabled={!ready} checked={checked.includes(id)} onChange={e=>save(e.target.checked?[...checked,id]:checked.filter(v=>v!==id))}/>{label}</label>})}</section>)}</div></>;
}
