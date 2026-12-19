import {collections,references,repo} from './catalog.mjs';
const $=id=>document.getElementById(id);
const flattened=Object.entries(collections).flatMap(([category,items])=>items.map(item=>({...item,category})));
const element=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
let category='Guides',revision=0;
function setCategory(value){category=value;for(const b of document.querySelectorAll('[data-category]'))b.setAttribute('aria-pressed',String(b.dataset.category===category));}
function matches(item,query){return JSON.stringify(item).normalize('NFC').toLocaleLowerCase().includes(query);}
function showResults(){
 revision++;$('reader').hidden=true;$('cards').hidden=false;
 const query=$('docs-search').value.trim().normalize('NFC').toLocaleLowerCase();
 const filtered=query?flattened.filter(item=>matches(item,query)):flattened.filter(item=>item.category===category);
 $('result-count').textContent=filtered.length+' '+(filtered.length===1?'result':'results')+(query?' across all categories':' in '+category);
 $('cards').replaceChildren();
 for(const item of filtered){
  const a=element('a',undefined,'doc-card');a.href='#'+item.id;
  const icon=element('img');icon.src='../brand/icons/'+item.icon+'.svg';icon.alt='';
  const details=element('div');details.append(element('h3',item.title),element('p',item.ml,'ml'));details.lastChild.lang='ml';details.append(element('p',item.desc),element('small',item.time?item.time+' · '+item.level:item.category+' · Markdown source'));
  a.append(icon,details,element('span','→','arrow'));a.lastChild.setAttribute('aria-hidden','true');$('cards').append(a);
 }
 if(!filtered.length)$('cards').append(element('p','No documents match your search. Try a topic such as Malayalam, API or Docker.','empty'));
}
function link(label,href,cls){const a=element('a',label,cls);a.href=href;return a;}
function copyCode(code){
 const wrapper=element('div');wrapper.append(element('pre',code));const copy=element('button','Copy code','copy');copy.type='button';copy.onclick=async()=>{try{await navigator.clipboard.writeText(code);copy.textContent='Copied';}catch{copy.textContent='Copy unavailable — select the code';}};wrapper.append(copy);return wrapper;
}
async function open(item,focus){
 const id=++revision;setCategory(item.category);$('cards').hidden=true;$('reader').hidden=false;$('result-count').textContent='';
 $('article-type').textContent=item.category+(item.time?' · '+item.time+' · '+item.level:'');
 $('article-title').textContent=item.title;$('article-summary').textContent=item.desc;$('article-body').replaceChildren();$('article-links').replaceChildren();
 if(focus)$('article-title').focus();
 if(item.steps){
  const list=element('ol');for(const step of item.steps){const li=element('li');li.append(element('h3',step.title));if(step.body)li.append(element('p',step.body));if(step.code)li.append(copyCode(step.code));list.append(li);}$('article-body').append(list);
  if(item.action)$('article-links').append(link(item.action.label,item.action.href,'primary'));
 }else{
  const url='./reference/'+item.file;
  $('article-body').append(element('p','Loading the bundled repository source…'));
  const download=link('Download Markdown',url);download.download=item.file;$('article-links').append(download,link('View source on GitHub',repo+'/blob/main/docs/'+item.file));
  try{const response=await fetch(url,{credentials:'omit'});if(!response.ok)throw Error('HTTP '+response.status);const source=await response.text();if(id!==revision)return;$('article-body').replaceChildren(element('pre',source,'reference-text'));}
  catch(error){if(id===revision)$('article-body').replaceChildren(element('p','Source unavailable: '+error.message+'. Retry after caching the app.'));}
 }
}
function sync(focus=false){const item=flattened.find(x=>location.hash==='#'+x.id);if(item){void open(item,focus);}else{showResults();}}
function clearArticle(){if(location.hash)history.pushState(null,'',location.pathname+location.search);showResults();}
for(const b of document.querySelectorAll('[data-category]'))b.onclick=()=>{setCategory(b.dataset.category);$('docs-search').value='';clearArticle();};
$('docs-search').oninput=clearArticle;$('back').onclick=()=>{clearArticle();$('docs-search').focus();};
addEventListener('hashchange',()=>sync(true));sync();
if('serviceWorker'in navigator){
 const update=async()=>{
  if(!navigator.serviceWorker.controller){$('cache-state').textContent='Offline worker not yet controlling this page';return;}
  try{
   const files=['index.html','docs.css','docs.mjs','catalog.mjs',...references.map(x=>'reference/'+x.file)];
   const entries=await Promise.all(files.map(f=>caches.match(new URL(f,location.href))));
   const count=entries.filter(Boolean).length;
   $('cache-state').textContent=count===files.length?'Documentation cached for offline use':'Documentation cache: '+count+' of '+files.length+' files available';
  }catch{$('cache-state').textContent='Offline cache status unavailable';}
 };
 navigator.serviceWorker.addEventListener('controllerchange',update);
 // Do not trigger a worker script update on an offline navigation.
 if(navigator.serviceWorker.controller)void update();
 else if(navigator.onLine)navigator.serviceWorker.register(new URL('../../kerallm-sw.js',location.href),{scope:new URL('../../',location.href).pathname}).then(update).catch(()=>{$('cache-state').textContent='Offline installation unavailable';});
 else $('cache-state').textContent='No active offline worker';
}else $('cache-state').textContent='Offline installation unsupported';
