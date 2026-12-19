// Local data conversion for Arrow. Scalar columns retain a single type;
// heterogeneous or nested values use explicit JSON text rather than implicit casts.
import {tableFromArrays,vectorFromArray,Float64,Utf8,Bool} from 'apache-arrow';
export function datasetToArrow(rows){
 if(!Array.isArray(rows)||!rows.length||rows.length>50000)throw Error('Import 1–50,000 rows first.');
 const names=new Set();
 for(const row of rows){
  if(!row||typeof row!=='object'||Array.isArray(row))throw Error('Expected object rows.');
  for(const name of Object.keys(row)){if(!name.trim()||name.length>200||name.includes('\0'))throw Error('Invalid column name.');names.add(name);}
  if(names.size>128)throw Error('SQL supports up to 128 columns.');
 }
 if(!names.size)throw Error('Dataset must contain columns.');
 if(new Set([...names].map(n=>n.toLowerCase())).size!==names.size)throw Error('SQL column names must be unique ignoring case.');
 const columns=Object.create(null);
 for(const name of names){
  const values=rows.map(row=>Object.hasOwn(row,name)?row[name]??null:null);
  const defined=values.filter(v=>v!==null);
  if(defined.some(v=>typeof v==='number'&&!Number.isFinite(v)))throw Error('Non-finite number in dataset.');
  if(defined.length&&defined.every(v=>typeof v==='number'))columns[name]=vectorFromArray(values,new Float64());
  else if(defined.length&&defined.every(v=>typeof v==='boolean'))columns[name]=vectorFromArray(values,new Bool());
  else columns[name]=vectorFromArray(values.map(v=>v===null?null:typeof v==='string'?v:JSON.stringify(v)),new Utf8());
 }
 return tableFromArrays(columns);
}
export function boundedSelect(value){
 if(typeof value!=='string'||value.length>10000)throw Error('SQL limit: 10,000 characters.');
 const query=value.trim().replace(/;$/,'').trim();
 if(!/^(select|with)\b/i.test(query)||query.includes(';'))throw Error('Use one SELECT or WITH query without embedded semicolons.');
 return 'SELECT * FROM ('+query+') AS kerallm_result LIMIT 201';
}
