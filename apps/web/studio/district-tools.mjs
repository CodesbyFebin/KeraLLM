const topics = ['Farming','Rain','Travel','Education','Health','Sea','Hills','River','Festival','Food','Art','Music','Sports','Technology','Trade','Panchayat','School','Library','Fishing','Kudumbashree','Onam','Vishu','Kathakali','Ayurveda'];
export function districtIndex(data){
 if(!Array.isArray(data?.districts)||data.districts.length!==14)throw Error('Expected 14 supplied district records');
 const seen=new Set();
 return data.districts.map(d=>{
  if(typeof d.en!=='string'||typeof d.ml!=='string'||seen.has(d.en)||!Array.isArray(d.topics)||d.topics.length!==topics.length||new Set(d.topics).size!==topics.length||d.topics.some(t=>typeof t!=='string'||!t.trim()))throw Error('Invalid district record');
  seen.add(d.en);
  return {id:d.en.toLowerCase(),en:d.en,ml:d.ml,topics:d.topics.map((ml,i)=>({id:topics[i].toLowerCase(),en:topics[i],ml}))};
 });
}
export function findDistricts(index,query=''){
 const q=query.trim().toLocaleLowerCase();
 return index.filter(d=>[d.en,d.ml].some(s=>s.toLocaleLowerCase().includes(q)));
}
export function districtPrompt(index,district,topic){
 const d=index.find(r=>r.id===district),t=d?.topics.find(r=>r.id===topic);
 if(!d||!t)throw Error('Select a district and topic');
 return `Explain ${t.en} in ${d.en} district, Kerala, in Malayalam (${d.ml} · ${t.ml}). Distinguish general background from current local facts; say when information is uncertain or needs an official source. Do not invent current services, medical guidance, statistics or schedules.`;
}
