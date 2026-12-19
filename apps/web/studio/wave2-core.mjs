import {normalizeMalayalam,asciiDigits} from './language-tools.mjs';
export const CAPS=Object.freeze({short:32,balanced:128,detailed:256});
export const boundedProviders=Object.freeze(['transformers','webllm','wllama']);
export function generationCap(preset,remaining=Infinity,lowMemory=false){
 if(!Object.hasOwn(CAPS,preset)||!(remaining===Infinity||Number.isInteger(remaining)&&remaining>=0))throw Error('Invalid generation budget.');
 return Math.min(CAPS[preset],remaining,lowMemory?64:256);
}
export function chargeBudget(remaining,cap,reported){
 if(!Number.isInteger(cap)||cap<0)throw Error('Invalid reserved cap.');
 // Aborts/errors or engines without usage receipts consume the reservation.
 const used=Number.isInteger(reported)&&reported>=0?reported:cap;
 return Math.max(0,remaining-used);
}
export function freshness({generatedAt,sourceDates=[],now=Date.now(),maxDays=30}={}){
 if(!Number.isFinite(now)||!Number.isFinite(maxDays)||maxDays<0)throw Error('Invalid freshness policy');
 const generation=Date.parse(generatedAt);
 const valid=sourceDates.map(s=>Date.parse(s));
 if(!valid.length||valid.some(s=>!Number.isFinite(s)||s>now))return {generatedAt:Number.isFinite(generation)?new Date(generation).toISOString():null,status:'unknown',label:'Source date unknown — verify time-sensitive facts.'};
 const oldest=Math.min(...valid),stale=now-oldest>maxDays*86400000;
 return {generatedAt:Number.isFinite(generation)?new Date(generation).toISOString():null,status:stale?'stale':'dated',label:'Oldest source: '+new Date(oldest).toISOString().slice(0,10)+(stale?' · stale under '+maxDays+'-day policy; verify current information.':' · date recorded, not independently verified.')};
}
const DONATION_MODES=['never','corrections','chat'];
export function donationMode(value){if(!DONATION_MODES.includes(value))throw Error('Unknown donation mode.');return value;}
export function donationDraft(mode,{chat,corrections=[]},id,now){
 donationMode(mode);if(mode==='never')throw Error('Donation is off.');if(!id||!Number.isFinite(Date.parse(now)))throw Error('Invalid draft metadata');
 const payload=mode==='chat'?{messages:chat?.messages?.filter(m=>['user','assistant'].includes(m.role)&&typeof m.content==='string'&&m.content.trim()&&!m.failed&&!m.superseded).map(m=>({role:m.role,content:m.content}))||[]}:{corrections:corrections.filter(r=>r.id?.startsWith('correction:')&&r.review_status==='unreviewed'&&r.consent?.self_attested_adult_and_rights===true).map(({source,original,corrected,created_at,consent})=>({source,original,corrected,created_at,consent:{version:consent.version,scope:consent.scope,self_attested_adult_and_rights:true}}))};
 if(!Object.values(payload).some(v=>v.length))throw Error('No selected content to stage.');
 if(new TextEncoder().encode(JSON.stringify(payload)).length>256*1024)throw Error('Donation draft exceeds 256 KiB.');
 return {id:'donation:'+id,schema_version:1,mode,created_at:now,scope:'local export only; no training authorization',payload,training_eligible:false};
}
export function notebookRecord({title,body,question='',createdAt},id,now){
 if(typeof id!=='string'||!id)throw Error('Missing notebook ID');
 for(const [v,n] of [[title,200],[body,20000],[question,10000]])if(typeof v!=='string'||v.length>n)throw Error('Invalid note fields.');
 if(!title.trim()||!body.trim())throw Error('Title and note required.');
 const date=createdAt??now;if(!Number.isFinite(Date.parse(date)))throw Error('Invalid note date.');
 return {id:'note:'+id,title,body,question,createdAt:new Date(date).toISOString()};
}
export function importNotes(input,makeId){
 if(!input||input.version!==1||!Array.isArray(input.notes)||input.notes.length>500)throw Error('Invalid notebook export.');
 return input.notes.map(n=>notebookRecord(n,makeId(),new Date().toISOString()));
}
export function searchNotes(notes,query){const q=normalizeMalayalam(String(query).trim()).text.toLowerCase();return notes.filter(n=>!q||normalizeMalayalam([n.title,n.body,n.question].join(' ')).text.toLowerCase().includes(q));}
export function words(text){return [...new Intl.Segmenter('ml',{granularity:'word'}).segment(String(text))];}
export function textStats(text,wpm=120){
 if(!Number.isFinite(wpm)||wpm<=0)throw Error('Invalid reading speed.');
 const parts=words(text).filter(x=>x.isWordLike),counts=new Map();
 for(const part of parts){const k=normalizeMalayalam(part.segment).text.toLowerCase();counts.set(k,(counts.get(k)||0)+1);}
 const sentences=[...new Intl.Segmenter('ml',{granularity:'sentence'}).segment(text)].filter(x=>x.segment.trim()).length;
 return {words:parts.length,sentences,minutes:parts.length/wpm,meanWordsPerSentence:sentences?parts.length/sentences:0,frequency:[...counts].map(([word,count])=>({word,count})).sort((a,b)=>b.count-a.count||a.word.localeCompare(b.word,'ml'))};
}
export async function sha256File(file,expected){
 if(!/^[a-f0-9]{64}$/i.test(expected.trim()))throw Error('Enter a trusted 64-digit SHA-256 digest.');
 if(file.size>256*1024*1024)throw Error('File over 256 MiB; use streaming verification outside this app.');
 const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('');
 return {digest,matches:digest===expected.trim().toLowerCase(),file:file.name};
}
// Explicit place-value word expression, not natural legal/cheque wording.
const units=['പൂജ്യം','ഒന്ന്','രണ്ട്','മൂന്ന്','നാല്','അഞ്ച്','ആറ്','ഏഴ്','എട്ട്','ഒമ്പത്'];
const places=['','പത്ത്','നൂറ്','ആയിരം','പതിനായിരം','ലക്ഷം','പത്ത് ലക്ഷം','കോടി','പത്ത് കോടി'];
export function numberWordExpression(input){
 const raw=asciiDigits(String(input).trim());if(!/^(?:\d+|\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)$/.test(raw))throw Error('Enter a whole number with valid digit grouping.');
 const value=Number(raw.replaceAll(',',''));if(!Number.isSafeInteger(value)||value<0||value>100000000)throw Error('Range: 0 to 10 crore.');
 if(value===0)return units[0];const digits=String(value).split('').reverse();return digits.map((d,i)=>d==='0'?'':units[+d]+(places[i]?' × '+places[i]:'' )).reverse().filter(Boolean).join(' + ');
}
export function parseWordExpression(text){
 if(text===units[0])return 0;let result=0,prev=Infinity;
 for(const term of text.split(' + ')){const [word,place='',...extras]=term.split(' × '),n=units.indexOf(word),pos=places.indexOf(place);if(extras.length||n<1||pos<0||pos>=prev)throw Error('Not a canonical place-value expression.');prev=pos;result+=n*10**pos;}
 if(result>100000000||numberWordExpression(String(result))!==text)throw Error('Not a canonical place-value expression.');return result;
}
export function structureStats(text){const paragraphs=String(text).trim().split(/\n\s*\n/u).filter(Boolean);return {paragraphs:paragraphs.length,bulletLines:String(text).split('\n').filter(s=>/^\s*(?:[-•*]|\d+[.)])\s+/u.test(s)).length,words:textStats(text).words};}
