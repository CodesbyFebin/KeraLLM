export const errorCodes=Object.freeze(['generation-failed','indexing-failed','storage-failed','browser-error','unhandled-rejection']);
export function diagnostic(code,now=new Date()){
 if(!errorCodes.includes(code))throw Error('Unknown diagnostic code');
 // No exception messages, stack, URLs, prompts, device fingerprints or identifiers.
 return {id:'diagnostic:'+crypto.randomUUID(),code,at:now.toISOString()};
}
export function diagnostics(records){return records.filter(r=>typeof r.id==='string'&&r.id.startsWith('diagnostic:')&&errorCodes.includes(r.code)).map(({code,at})=>({code,at}));}
export function usageRow({provider,elapsedMs,tokens,output,beforeBattery,afterBattery}){
 return {provider,elapsedMs:Math.round(elapsedMs),tokens:Number.isInteger(tokens)&&tokens>=0?tokens:null,outputBytes:new TextEncoder().encode(output).length,batteryDeltaPercentagePoints:Number.isFinite(beforeBattery)&&Number.isFinite(afterBattery)?Math.round((afterBattery-beforeBattery)*10000)/100:null};
}
