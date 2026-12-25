import corpus from './knowledge/kerala-wikidata.json';
import {embedBatch,releaseEmbedding,embeddingVersion,similarity} from './rag.js';
import {get,put} from './storage.js';

const key='knowledge-index:'+corpus.revision+':'+embeddingVersion;
async function index(progress){
 const stored=await get('workspace',key);
 if(stored?.entries?.length===corpus.records.length*2)return stored.entries;
 const entries=corpus.records.flatMap(row=>Object.entries(row.text).map(([lang,text])=>({id:row.id,lang,text,source:row.source,license:row.license})));
 for(let i=0;i<entries.length;i+=4){
   progress({status:'Indexing Wikidata '+(i+1)+'/'+entries.length});
   const batch=entries.slice(i,i+4);
   const vectors=await embedBatch(batch.map(row=>'passage: '+row.text),progress);
   batch.forEach((row,j)=>row.vector=vectors[j]);
 }
 await put('workspace',{id:key,entries});
 return entries;
}
export async function knowledgeSearch(question,progress=()=>{}){
 try{
   const entries=await index(progress);
   const [vector]=await embedBatch(['query: '+question],progress);
   const lang=/[\u0D00-\u0D7F]/.test(question)?'ml':'en';
   return entries.filter(row=>row.lang===lang).map(row=>({...row,score:similarity(vector,row.vector)}))
    .sort((a,b)=>b.score-a.score).slice(0,3);
 }finally{await releaseEmbedding();}
}
