import {steps, speeds, stepIndex} from './steps.mjs';
const $=id=>document.getElementById(id);
let index=0, playing=false, timer=null, delay=speeds[0];
const nav=$('steps');
const buttons=steps.map((step,i)=>{
  const button=document.createElement('button');
  button.type='button';
  button.textContent=step.title;
  button.setAttribute('aria-label',`Tour frame ${i+1}: ${step.title}`);
  button.addEventListener('click',()=>{pause();index=i;render();});
  nav.append(button);
  return button;
});
function render(){
  const step=steps[index];
  $('step-number').textContent=`${index+1} / ${steps.length}`;
  $('module-icon').src='/studio/brand/icons/'+step.icon+'.svg';
  $('module-title').textContent=step.title;
  $('module-text').textContent=step.text;
  $('open-module').href=step.href;
  $('open-module').setAttribute('aria-label','Open '+step.title);
  $('progress').max=steps.length;
  $('progress').value=index+1;
  buttons.forEach((button,i)=>{if(i===index)button.setAttribute('aria-current','step');else button.removeAttribute('aria-current');});
}
function schedule(){
  clearTimeout(timer);
  timer=playing?setTimeout(()=>{index=stepIndex(index,1);render();schedule();},delay):null;
}
function setPlaying(value){
  playing=value;
  $('frame').setAttribute('aria-live',playing?'off':'polite');
  $('play').textContent=playing?'Pause tour':'Play tour';
  schedule();
}
function pause(){setPlaying(false);}
function move(dir){pause();index=stepIndex(index,dir);render();}
$('play').addEventListener('click',()=>setPlaying(!playing));
$('previous').addEventListener('click',()=>move(-1));
$('next').addEventListener('click',()=>move(1));
$('stop').addEventListener('click',()=>{pause();index=0;render();});
$('speed').addEventListener('change',()=>{const next=Number($('speed').value);if(speeds.includes(next)){delay=next;schedule();}});
$('open-module').addEventListener('click',pause);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){pause();return;}
  if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||(e.target instanceof Element&&e.target.closest('input,select,textarea,[contenteditable]')))return;
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();move(e.key==='ArrowLeft'?-1:1);}
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});
window.addEventListener('pagehide',pause);
render();
if('serviceWorker' in navigator)navigator.serviceWorker.register('/kerallm-sw.js',{scope:'/'}).catch(()=>{});
