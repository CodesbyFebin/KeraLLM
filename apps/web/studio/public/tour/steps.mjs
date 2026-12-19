// Navigation only: opening a module requires a deliberate click.
const studio = '/studio/index.html';
const learn = '/studio/learn/index.html';
export const steps = Object.freeze([
  {title:'Home', icon:'house', href:'/', text:'Discover the Malayalam-first workspace and check browser capabilities.'},
  {title:'KeraChat', icon:'message-square', href:studio+'#chat', text:'Chat in Malayalam or Manglish. Choose a real local or consented cloud engine.'},
  {title:'KeraVoice', icon:'mic', href:studio+'#voice', text:'Use microphone dictation with permission and listen using available voices.'},
  {title:'KeraLearn', icon:'book-open', href:learn, text:'Explore 78 Malayalam script items and bundled pronunciation audio.'},
  {title:'KeraLearn Quiz', icon:'book-open', href:learn+'#quiz', text:'Answer eight generated questions and track your own results locally.'},
  {title:'KeraCreate', icon:'sparkles', href:studio+'#create', text:'Prepare Malayalam creative briefs and open the authenticated media workspace.'},
  {title:'KeraAgents', icon:'bot', href:studio+'#cowork', text:'Manage agent projects, tasks and tools. Execution requires the configured runtime.'},
  {title:'KeraData', icon:'database', href:studio+'#data', text:'Inspect the imported dataset registry and corpus evidence.'},
  {title:'KeraLab', icon:'flask-conical', href:studio+'#lab', text:'Run trusted Python and SQL locally in real WebAssembly runtimes.'},
  {title:'KeraTrain', icon:'cpu', href:studio+'#train', text:'Review measured corpus processing and proposed training configurations.'},
  {title:'KeraBench', icon:'gauge', href:studio+'#bench', text:'Inspect evaluation coverage and recorded results without invented rankings.'},
  {title:'KeraHub', icon:'globe', href:studio+'#models', text:'Find model artifacts, compatibility information and local runtime options.'},
  {title:'Datasets', icon:'database', href:'/lab#datasets', text:'Authenticate to upload, inspect and manage private datasets.'},
  {title:'Competitions', icon:'gauge', href:'/lab#competitions', text:'Authenticate to publish challenges or submit predictions for real exact-match scoring.'},
  {title:'KeraLLM Ecosystem', icon:'layout-grid', href:'/', text:'Return to the unified workspace and explore additional Malayalam tools.'},
].map(Object.freeze));
export const speeds = Object.freeze([1400,330]);
export function stepIndex(index, direction) {
  return (index + direction + steps.length) % steps.length;
}
