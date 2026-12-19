// Meta CSP is applied before executable/linked content. This cannot replace
// response-header policies for standalone workers or frame-ancestors.
const shared="default-src 'none'; base-uri 'none'; object-src 'none'; form-action 'none'; manifest-src 'self'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' blob: data:; frame-src 'none'";
const local=shared+"; script-src 'self'; style-src 'self'; connect-src 'self'; worker-src 'self'";
const modelSources=[
 'https://huggingface.co',
 'https://cdn-lfs.huggingface.co',
 'https://cdn-lfs.hf.co',
 'https://cdn-lfs-us-1.hf.co',
 'https://cdn-lfs-eu-1.hf.co',
 'https://cas-bridge.xethub.hf.co',
 'https://raw.githubusercontent.com/mlc-ai/binary-mlc-llm-libs/',
];
// DuckDB/Arrow constructs functions dynamically; keep unsafe-eval limited to Studio.
const studio=shared.replace("frame-src 'none'","frame-src 'self'")+"; script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; connect-src 'self' blob: "+modelSources.join(' ');
export function injectPolicy(html,isStudio=false,bootstrapHash){
 const policy=isStudio?studio.replace("script-src 'self'","script-src 'self' 'sha256-"+bootstrapHash+"'"):local;
 // Put CSP immediately after <head>, before scripts, styles and resource hints.
 return html.replace(/<head>/i,'<head><meta http-equiv="Content-Security-Policy" content="'+policy+'">');
}
