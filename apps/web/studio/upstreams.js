import audit from '../../../docs/roadmap/upstream-audit.json';
import cptProfile from '../../../training/v3/verification/cpt-token-profile.json';
import corpusProfile from '../../../training/v3/verification/corpus-polars-profile.json';
import tokenizerComparison from '../../../training/v3/verification/indic-shift-comparison.json';
const $=id=>document.getElementById(id);
const labels={'new-integration':'New, tested integration','existing-integration':'Existing integration','existing-optional':'Existing recipe / optional service','reference-only':'Reference only','license-review':'License review required','unresolved':'Unavailable / unresolved','archived-reference':'Archived reference'};
const size=20;
let page=0;
function text(tag,value){const node=document.createElement(tag);node.textContent=value;return node;}
function link(repo){
 const name=repo?.canonical;
 if(!name||!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(name))return text('span','No verified repository link');
 const a=text('a',name);a.href='https://github.com/'+name;a.target='_blank';a.rel='noopener noreferrer';return a;
}
function render(){
 const needle=$('upstreamQuery').value.toLowerCase().trim(),filter=$('upstreamFilter').value;
 const filtered=audit.repositories.filter(record=>(!filter||record.decision===filter)&&(!needle||[
  record.requested,record.canonical,record.alternative?.canonical,record.package,record.license,record.reason,...record.references.map(r=>r.category)
 ].filter(Boolean).join(' ').toLowerCase().includes(needle)));
 page=Math.max(0,Math.min(page,Math.ceil(filtered.length/size)-1));
 const box=$('upstreamList');box.replaceChildren();
 for(const row of filtered.slice(page*size,(page+1)*size)){
  const article=text('article','');article.className='module-card';
  const effective=row.status==='verified'?row:row.alternative?.status==='verified'?row.alternative:null;
  article.append(text('h3',row.requested),text('p',labels[row.decision]));
  if(row.status!=='verified')article.append(text('p','Submitted path unavailable · '+(row.alternative?.status==='verified'?'related upstream candidate verified':'no verified candidate')));
  if(effective)article.append(link(effective),text('p','Repository license metadata: '+(effective.license||'Not identified')+(effective.archived?' · Archived':'')));
  article.append(text('p',row.reason));
  if(row.package)article.append(text('code',row.package));
  article.append(text('small',row.references.map(r=>r.source+' #'+r.row).join(' · ')));
  box.append(article);
 }
 $('upstreamCount').textContent=filtered.length+' matching repositories · '+(filtered.length?(page*size+1)+'–'+Math.min((page+1)*size,filtered.length):'none');
 $('upstreamPrev').disabled=page===0;$('upstreamNext').disabled=(page+1)*size>=filtered.length;
}
export function initUpstreams(){
 const exact=audit.repositories.filter(r=>r.status==='verified').length;
 const related=audit.repositories.filter(r=>r.status!=='verified'&&r.alternative?.status==='verified').length;
 $('upstreamSummary').textContent=audit.repositories.length+' submitted names audited · '+exact+' exact/redirected paths confirmed · '+related+' related alternatives confirmed · '+(audit.repositories.length-exact-related)+' unresolved · checked '+audit.audited_on;
 for(const [key,label] of Object.entries(labels)){$('upstreamFilter').add(new Option(label,key));}
 $('upstreamQuery').oninput=$('upstreamFilter').onchange=()=>{page=0;render();};
 $('upstreamPrev').onclick=()=>{page--;render();};$('upstreamNext').onclick=()=>{page++;render();};
 $('upstreamDownload').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(audit,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='kerallm-upstream-audit.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
 const stats=corpusProfile.stats;
 $('cptEvidence').textContent=cptProfile.tokens.toLocaleString('en-US')+' actual BPE tokens · '+cptProfile.documents+' documents · full-document encoding, no special tokens. Tokenizer SHA-256: '+cptProfile.tokenizer_sha256.slice(0,12)+'…';
 $('cptCoverage').replaceChildren(...cptProfile.targets.map(target=>{
  const row=document.createElement('div');row.className='cpt-target';const label=text('p',target.tokens.toLocaleString('en-US')+' token target · '+target.coverage_percent.toFixed(3)+'% of target · '+target.corpus_multiple.toFixed(1)+'× the current corpus');const bar=document.createElement('progress');bar.max=target.tokens;bar.value=cptProfile.tokens;bar.setAttribute('aria-label',target.tokens.toLocaleString('en-US')+' token corpus target');row.append(label,bar);return row;
 }));
 $('profileEvidence').textContent=stats.rows+' documents · '+stats.exact_duplicate_nonempty_rows+' exact duplicate nonempty rows · '+stats.malayalam_block_characters.toLocaleString()+' Malayalam-block characters (actual local Polars scan; not a license review).';
 $('indicShiftRows').replaceChildren(...tokenizerComparison.results.map(r=>{
  const row=document.createElement('tr');row.append(text('th',r.name),text('td',String(r.tokens_per_word)),text('td',r.exact_roundtrips+'/'+tokenizerComparison.sentences));return row;
 }));
 $('artifactReportExport').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify({corpusProfile,cptProfile,tokenizerComparison},null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='kerallm-artifact-preflight.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
 render();
}
