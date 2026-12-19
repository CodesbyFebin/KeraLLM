import wabtFactory from 'wabt';
import {readFile} from 'node:fs/promises';
export async function compileKeraCore(){
 const wabt=await wabtFactory();
 const parsed=wabt.parseWat('keracore.wat',await readFile(new URL('./keracore.wat',import.meta.url),'utf8'));
 try{parsed.validate();return parsed.toBinary({canonicalize_lebs:true,write_debug_names:true}).buffer;}finally{parsed.destroy();}
}
