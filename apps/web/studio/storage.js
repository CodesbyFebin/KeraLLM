const DB='kerallm-studio';
function open(){return new Promise((resolve,reject)=>{const r=indexedDB.open(DB,3);r.onupgradeneeded=()=>{for(const name of ['chats','docs','prefs','workspace'])if(!r.result.objectStoreNames.contains(name))r.result.createObjectStore(name,{keyPath:'id'});};r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('Close other KeraLLM tabs to upgrade storage'));});}
async function operation(store,mode,action){const db=await open();try{return await new Promise((resolve,reject)=>{const tx=db.transaction(store,mode);const r=action(tx.objectStore(store));tx.oncomplete=()=>resolve(r.result);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error);});}finally{db.close();}}
export const all=store=>operation(store,'readonly',s=>s.getAll());
export const put=(store,value)=>operation(store,'readwrite',s=>s.put(value));
export const clear=store=>operation(store,'readwrite',s=>s.clear());
export const get=(store,id)=>operation(store,'readonly',s=>s.get(id));

export const remove=(store,id)=>operation(store,'readwrite',s=>s.delete(id));
export async function putMany(store,values){const db=await open();try{await new Promise((resolve,reject)=>{const tx=db.transaction(store,'readwrite');const s=tx.objectStore(store);for(const value of values)s.put(value);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error);});}finally{db.close();}}
