const CHILLU = new Map([['ണ്','ൺ'],['ന്','ൻ'],['ര്','ർ'],['ല്','ൽ'],['ള്','ൾ'],['ക്','ൿ']]);
const DIGITS='൦൧൨൩൪൫൬൭൮൯';
export const asciiDigits = text => String(text).replace(/[൦-൯]/gu,c=>String(DIGITS.indexOf(c)));
export const malayalamDigits = text => String(text).replace(/[0-9]/g,c=>DIGITS[Number(c)]);
export function normalizeMalayalam(text,{digits=false}={}){
 let canonical=String(text).normalize('NFC');for(const [legacy,atomic] of CHILLU)canonical=canonical.replaceAll(legacy+'\u200d',atomic);
 // A Malayalam ZWNJ can intentionally prevent a conjunct; preserve it and non-Malayalam joiners.
 return {text:digits?asciiDigits(canonical):canonical,warnings:[...(canonical.includes('\u200c')?['ZWNJ preserved: review intended non-joining.']:[]),...(/്്/u.test(canonical)?['Repeated virama: review spelling manually.']:[])]};
}
const MONTHS=['ജനുവരി','ഫെബ്രുവരി','മാർച്ച്','ഏപ്രിൽ','മേയ്','ജൂൺ','ജൂലൈ','ഓഗസ്റ്റ്','സെപ്റ്റംബർ','ഒക്ടോബർ','നവംബർ','ഡിസംബർ'];
export function parseDate(value){
 const v=normalizeMalayalam(asciiDigits(value.trim())).text;
 let d,m,y;const numeric=v.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
 if(numeric){[,d,m,y]=numeric.map(Number);}else{const named=v.match(/^(\d{1,2})\s+(\S+)\s+(\d{4})$/u);if(!named)throw Error('Use dd/mm/yyyy or day Malayalam-month yyyy.');d=+named[1];m=MONTHS.indexOf(named[2])+1;y=+named[3];}
 if(y<1000||y>9999||m<1||m>12||d<1)throw Error('Invalid calendar date.');
 const date=new Date(Date.UTC(y,m-1,d));if(date.getUTCDate()!==d||date.getUTCMonth()!==m-1)throw Error('Invalid calendar date.');
 const pad=n=>String(n).padStart(2,'0');return {iso:y+'-'+pad(m)+'-'+pad(d),malayalam:malayalamDigits(d+' '+MONTHS[m-1]+' '+y)};
}
export function parseAmount(value){
 const v=asciiDigits(value.trim()).replace(/^₹\s*|^INR\s*/i,'');
 const match=v.match(/^([+-]?)(\d+(?:,\d+)*)(?:\.(\d{1,2}))?\s*(lakh|crore|ലക്ഷം|കോടി)?$/iu);
 if(!match)throw Error('Use a decimal amount with optional lakh/crore, up to two decimal digits.');
 const [,sign,whole,fraction='',unit='']=match;
 if(whole.includes(',')&&!/^\d{1,2}(?:,\d{2})*,\d{3}$|^\d{1,3}(?:,\d{3})+$/.test(whole))throw Error('Invalid digit grouping.');
 const multiplier=/^(lakh|ലക്ഷം)$/iu.test(unit)?100000n:/^(crore|കോടി)$/iu.test(unit)?10000000n:1n;
 if(whole.length>30)throw Error('Amount too long.');
 const paise=(BigInt(whole.replaceAll(',',''))*100n+BigInt(fraction.padEnd(2,'0')||'0'))*multiplier*(sign==='-'?-1n:1n);
 const abs=paise<0n?-paise:paise;const decimal=(paise<0n?'-':'')+(abs/100n)+'.'+String(abs%100n).padStart(2,'0');
 return {paise:paise.toString(),decimal,malayalam:'₹'+malayalamDigits(decimal)};
}
export const lexicon=[
 ['നമസ്കാരം','namaskaram','hello','നമസ്കാരം, സുഖമാണോ?'],['നന്ദി','nandi','thanks','സഹായത്തിന് നന്ദി.'],['വെള്ളം','vellam','water','വെള്ളം കുടിക്കൂ.'],['വീട്','veedu','house','ഇത് എന്റെ വീടാണ്.'],['അമ്മ','amma','mother','അമ്മ വീട്ടിലുണ്ട്.'],['അച്ഛൻ','achan','father','അച്ഛൻ വന്നു.'],['യാത്ര','yathra','journey','യാത്ര തുടങ്ങി.'],['ചായ','chaya','tea','ചായ വേണം.'],['പുസ്തകം','pusthakam','book','പുസ്തകം വായിക്കൂ.'],['മരം','maram','tree','മരം വളരുന്നു.'],['മഴ','mazha','rain','മഴ പെയ്യുന്നു.'],['പുഴ','puzha','river','പുഴ ഒഴുകുന്നു.'],['പൂവ്','poovu','flower','പൂവ് വിരിഞ്ഞു.'],['പച്ച','pacha','green','ഇല പച്ചയാണ്.'],['സൂര്യൻ','sooryan','sun','സൂര്യൻ ഉദിച്ചു.'],['നിലാവ്','nilavu','moonlight','നിലാവ് പരന്നു.'],['കടൽ','kadal','sea','കടൽ കാണാം.'],['കാറ്റ്','kaattu','wind','കാറ്റ് വീശുന്നു.'],['മണ്ണ്','mannu','soil','മണ്ണ് നനഞ്ഞു.'],['കിളി','kili','bird','കിളി പറന്നു.'],['മീൻ','meen','fish','മീൻ നീന്തുന്നു.'],['പാൽ','paal','milk','പാൽ കുടിക്കൂ.'],['പഴം','pazham','fruit','പഴം കഴിക്കൂ.'],['അരി','ari','rice','അരി വാങ്ങണം.'],['വഴി','vazhi','way','വഴി കാണിക്കൂ.'],['സമയം','samayam','time','സമയം എത്രയായി?'],['പേര്','peru','name','പേര് എന്താണ്?'],['സുഹൃത്ത്','suhruthu','friend','സുഹൃത്ത് വന്നു.'],['സ്കൂൾ','school','school','സ്കൂൾ തുറന്നു.'],['പാട്ട്','paattu','song','പാട്ട് കേൾക്കൂ.'],['നാട്','naadu','homeland','നാട് ഓർമ്മ വന്നു.'],['കുട്ടി','kutti','child','കുട്ടി കളിക്കുന്നു.']
].map(([ml,roman,en,example])=>({ml,roman,en,example}));
export function lookup(text){const q=normalizeMalayalam(String(text).trim()).text.toLocaleLowerCase();return q?lexicon.filter(w=>[w.ml,w.roman,w.en].some(s=>s.toLocaleLowerCase().includes(q))):[];}
export function transliterateKnown(text){const byRoman=new Map(lexicon.filter(w=>w.roman!==w.en).map(w=>[w.roman,w.ml]));return text.replace(/[A-Za-z]+/g,w=>byRoman.get(w.toLowerCase())||w);}
export function dailyWord(date=new Date()){let day=Math.floor(Date.UTC(date.getFullYear(),date.getMonth(),date.getDate())/86400000);return lexicon[((day%lexicon.length)+lexicon.length)%lexicon.length];}
export function utf8Limit(text,max=2048){let bytes=0,out='';const enc=new TextEncoder();for(const {segment} of new Intl.Segmenter('ml',{granularity:'grapheme'}).segment(text)){const n=enc.encode(segment).length;if(bytes+n>max)break;bytes+=n;out+=segment;}return {text:out,bytes,truncated:out!==text};}
export function extractSentences(text,query){
 const terms=String(query).toLowerCase().trim().split(/\s+/).filter(Boolean);if(!terms.length)return [];
 return [...new Intl.Segmenter('ml',{granularity:'sentence'}).segment(text)].map((s,i)=>({number:i+1,quote:s.segment.trim()})).filter(s=>terms.some(t=>s.quote.toLowerCase().includes(t)));
}
export const shapingCases=['ക്ക','ങ്ങ','ച്ച','ഞ്ഞ','ട്ട','ണ്ണ','ത്ത','ന്ന','പ്പ','മ്മ','യ്യ','ല്ല','വ്വ','ള്ള','റ്റ','ങ്ക','ഞ്ച','ണ്ട','ന്ത','മ്പ','ക്ഷ','ജ്ഞ','സ്ത','ശ്ര','ത്ര'].flatMap(base=>['','ാ','ി','ീ','ു','ൂ','െ','ൈ'].map(s=>base+s));
