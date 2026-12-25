/** KeraRouter — task- and hardware-aware routing for the Studio.
 *
 * Deterministic, offline decisions:
 *  - Manglish → Malayalam conversion requests go to the KeraManglish engine.
 *  - Everything else uses a model: WebLLM when WebGPU is available, the imported
 *    GGUF (wllama) when one is loaded, otherwise the Transformers.js ONNX model.
 *  - Translation goes to KeraTranslate when the caller enables that capability
 *    (`route(prompt, {translate: true})`); otherwise it falls back to the model.
 */

export function detectTask(prompt) {
  const text = String(prompt || '');
  if (/മലയാളം ലിപിയിൽ എഴുതുക|transliterat|convert .*malayalam script/i.test(text)) return 'transliterate';
  if (/^\s*translate\b.*\bmalayalam\b/i.test(text) || /translate to malayalam/i.test(text)) return 'translate';
  return 'chat';
}

export function route(prompt, hardware = {}) {
  const task = detectTask(prompt);
  if (task === 'transliterate') return {task, engine: 'keramanglish'};
  if (task === 'translate' && hardware.translate) return {task, engine: 'keratranslate', dedicated: true};
  const engine = hardware.webgpu ? 'webllm' : hardware.gguf ? 'wllama' : 'transformers';
  return {task, engine, dedicated: false};
}

/** The sentence to transliterate when the prompt is a conversion request. */
export function conversionInput(prompt) {
  const text = String(prompt || '');
  const i = text.lastIndexOf(': ');
  return i >= 0 ? text.slice(i + 2) : text;
}

// Parse an explicitly supplied source/question pair without using benchmark labels.
export function suppliedContext(prompt){
 const match=String(prompt).match(/^\s*(?:context|സന്ദർഭം)\s*:\s*([\s\S]+?)\n\s*(?:question|ചോദ്യം)\s*:\s*([^\n]+)/i);
 return match?{context:match[1].trim(),question:match[2].trim()}:null;
}
export function translationInput(prompt){return String(prompt).replace(/^\s*translate\s+(?:(?:the following|this|from english)\s+)?(?:to|into)\s+malayalam\s*[:—-]?\s*/i,'').trim();}
