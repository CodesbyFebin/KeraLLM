/** KeraManglish — rule-based Manglish (Latin) → Malayalam script transliteration.
 *
 * A dedicated, offline, deterministic engine: a curated lexicon of common
 * Manglish words plus a character-level fallback for anything unknown. It is
 * not a language model and makes no translation claims; it converts the way a
 * word sounds, not its meaning.
 */

const LEXICON = {
  kaapi: 'കാപ്പി', paattu: 'പാട്ട്', nadakkum: 'നടക്കും', ezhuthi: 'എഴുതി', kavitha: 'കവിത', katha: 'കഥ', kaar: 'കാർ', appam: 'അപ്പം', choru: 'ചോറ്', radio: 'റേഡിയോ', vayichu: 'വായിച്ചു', 
  njan: 'ഞാൻ', njaan: 'ഞാൻ', ente: 'എന്റെ', enikku: 'എനിക്ക്', enik: 'എനിക്ക്', enthu: 'എന്ത്', enthaa: 'എന്താ',
  entha: 'എന്താ', avan: 'അവൻ', aval: 'അവൾ', avaru: 'അവർ', avanu: 'അവന്', avalkku: 'അവൾക്ക്', athu: 'അത്',
  ithu: 'ഇത്', njangal: 'ഞങ്ങൾ', namma: 'നമ്മൾ', nammal: 'നമ്മൾ', ningal: 'നിങ്ങൾ', than: 'താൻ', thanne: 'തന്നെ',
  thane: 'തന്നെ', achan: 'അച്ഛൻ', amma: 'അമ്മ', chettan: 'ചേട്ടൻ', chechi: 'ചേച്ചി', aniyan: 'അനിയൻ',
  aniyathi: 'അനിയത്തി', molu: 'മോൾ', monu: 'മോൻ', sahodaran: 'സഹോദരൻ', sahodaranmar: 'സഹോദരന്മാർ',
  suhruth: 'സുഹൃത്ത്', suhruthu: 'സുഹൃത്ത്', friend: 'സുഹൃത്ത്', teacher: 'ടീച്ചർ', aanu: 'ആണ്',
  aayirunnu: 'ആയിരുന്നു', undu: 'ഉണ്ട്', illa: 'ഇല്ല', venam: 'വേണം', vendam: 'വേണ്ട', poyi: 'പോയി', pokum: 'പോകും',
  povan: 'പോകാൻ', varunnu: 'വരുന്നു', vannu: 'വന്നു', varum: 'വരും', varan: 'വരാൻ', cheyyunnu: 'ചെയ്യുന്നു',
  cheythu: 'ചെയ്തു', cheyyan: 'ചെയ്യാൻ', parayunnu: 'പറയുന്നു', paranju: 'പറഞ്ഞു', parayan: 'പറയാൻ',
  padikkunnu: 'പഠിക്കുന്നു', padichu: 'പഠിച്ചു', padikkan: 'പഠിക്കാൻ', kalikkunnu: 'കളിക്കുന്നു', kalichu: 'കളിച്ചു',
  kalikkan: 'കളിക്കാൻ', kudikkunnu: 'കുടിക്കുന്നു', kudichu: 'കുടിച്ചു', kazhichu: 'കഴിച്ചു',
  kazhikkunnu: 'കഴിക്കുന്നു', urangunnu: 'ഉറങ്ങുന്നു', urangi: 'ഉറങ്ങി', vishakkunnu: 'വിശക്കുന്നു',
  vishannu: 'വിശന്നു', valarthunnu: 'വളർത്തുന്നു', odikkunnu: 'ഓടിക്കുന്നു', odi: 'ഓടി', paadi: 'പാടി',
  paadunnu: 'പാടുന്നു', undakki: 'ഉണ്ടാക്കി', undakkunnu: 'ഉണ്ടാക്കുന്നു', thannu: 'തന്നു', vangi: 'വാങ്ങി',
  vangunnu: 'വാങ്ങുന്നു', kaanan: 'കാണാൻ', kandu: 'കണ്ടു', kaanunnu: 'കാണുന്നു', kettu: 'കേട്ടു',
  ketkunnu: 'കേൾക്കുന്നു', snehikkunnu: 'സ്നേഹിക്കുന്നു', peyyunnu: 'പെയ്യുന്നു', peythu: 'പെയ്തു', poy: 'പോയി',
  vanna: 'വന്ന', poya: 'പോയ', nalla: 'നല്ല', muthal: 'മുതൽ', innu: 'ഇന്ന്', innale: 'ഇന്നലെ', naale: 'നാളെ',
  nale: 'നാളെ', rathri: 'രാത്രി', raavile: 'രാവിലെ', vaikittu: 'വൈകിട്ട്', ippol: 'ഇപ്പോൾ', kottayam: 'കോട്ടയം',
  thiruvananthapuram: 'തിരുവനന്തപുരം', kochi: 'കൊച്ചി', kozhikode: 'കോഴിക്കോട്', delhi: 'ഡൽഹി', kerala: 'കേരളം',
  malayalam: 'മലയാളം', veetil: 'വീട്ടിൽ', veedu: 'വീട്', veettil: 'വീട്ടിൽ', schoolil: 'സ്കൂളിൽ', school: 'സ്കൂൾ',
  kadalil: 'കടലിൽ', kadal: 'കടൽ', kollam: 'കൊല്ലം', alappuzha: 'ആലപ്പുഴ', peru: 'പേര്', pusthakam: 'പുസ്തകം',
  putthakam: 'പുസ്തകം', chaya: 'ചായ', paal: 'പാൽ', pal: 'പാൽ', payasam: 'പായസം', mazha: 'മഴ', poocha: 'പൂച്ച',
  naaya: 'നായ', pookkal: 'പൂക്കൾ', poovu: 'പൂവ്', maram: 'മരം', appam: 'അപ്പം', cycle: 'സൈക്കിൾ', cinema: 'സിനിമ',
  football: 'ഫുട്ബോൾ', pen: 'പേന', apple: 'ആപ്പിൾ', chorum: 'ചോറും', choru: 'ചോറ്', onnu: 'ഒന്ന്',
  randu: 'രണ്ട്', moonnu: 'മൂന്ന്', naalu: 'നാല്', anju: 'അഞ്ച്', aaru: 'ആറ്', ezhu: 'ഏഴ്', ettu: 'എട്ട്',
  onpathu: 'ഒമ്പത്', pathu: 'പത്ത്', evide: 'എവിടെ', ethra: 'എത്ര', aara: 'ആര്', aar: 'ആര്', engene: 'എങ്ങനെ',
  engane: 'എങ്ങനെ', eppol: 'എപ്പോൾ', ethu: 'ഏത്', oru: 'ഒരു', ee: 'ഈ', aa: 'ആ', ella: 'എല്ലാ', koodi: 'കൂടി',
  koode: 'കൂടെ', il: 'ഇൽ', ninnu: 'നിന്ന്', ninn: 'നിന്ന്', anu: 'അനു', ravi: 'രവി', ammu: 'അമ്മു', geetha: 'ഗീത',
  suresh: 'സുരേഷ്', lakshmi: 'ലക്ഷ്മി', krishna: 'കൃഷ്ണ',
};

const VOWEL_LETTERS = {a: 'അ', aa: 'ആ', i: 'ഇ', ee: 'ഈ', u: 'ഉ', oo: 'ഊ', e: 'എ', ai: 'ഐ', o: 'ഒ', au: 'ഔ'};
const VOWEL_SIGNS = {a: '', aa: 'ാ', i: 'ി', ee: 'ീ', u: 'ു', oo: 'ൂ', e: 'െ', ai: 'ൈ', o: 'ൊ', au: 'ൗ'};
const CONSONANTS = {
  kh: 'ഖ', gh: 'ഘ', chh: 'ഛ', ch: 'ച', jh: 'ഝ', nj: 'ഞ', ng: 'ങ', th: 'ത', dh: 'ധ', ph: 'ഫ', bh: 'ഭ', sh: 'ശ', zh: 'ഴ',
  tt: 'ട്ട', ll: 'ല്ല', rr: 'റ്റ', kk: 'ക്ക', pp: 'പ്പ', mm: 'മ്മ', nn: 'ന്ന', n: 'ന', k: 'ക', g: 'ഗ', j: 'ജ', t: 'ട', d: 'ഡ',
  p: 'പ', b: 'ബ', m: 'മ', y: 'യ', r: 'ര', l: 'ല', v: 'വ', s: 'സ', h: 'ഹ', f: 'ഫ', z: 'സ', q: 'ക്വ', x: 'ക്സ',
};
const CHILLU = {n: 'ൻ', r: 'ർ', l: 'ൽ', ll: 'ൾ', m: 'ം', k: 'ക്', t: 'ത്', p: 'പ്'};

const keys = map => Object.keys(map).sort((a, b) => b.length - a.length);

function wordToMalayalam(word) {
  const lower = word.toLowerCase();
  if (LEXICON[lower]) return LEXICON[lower];
  let out = '';
  let i = 0;
  const n = lower.length;
  while (i < n) {
    // vowels at the start of the word, or right after another vowel, are letters
    let matched = null;
    if (i === 0 || !/[a-z]/.test(lower[i - 1] ?? '') || /[aeiou]/.test(lower[i - 1])) {
      for (const v of keys(VOWEL_LETTERS)) if (lower.startsWith(v, i)) { matched = {type: 'vowel', v}; break; }
    }
    if (!matched) {
      for (const c of keys(CONSONANTS)) if (lower.startsWith(c, i)) { matched = {type: 'consonant', c}; break; }
    }
    if (!matched) { i += 1; continue; }
    if (matched.type === 'vowel') { out += VOWEL_LETTERS[matched.v]; i += matched.v.length; continue; }
    // consonant: look for a following vowel sign
    const after = i + matched.c.length;
    let sign = null;
    for (const v of keys(VOWEL_SIGNS)) if (lower.startsWith(v, after)) { sign = {v}; break; }
    out += CONSONANTS[matched.c];
    if (sign) { out += VOWEL_SIGNS[sign.v]; i = after + sign.v.length; continue; }
    // no vowel: chillu at the end of the word, virama before another consonant
    if (after >= n) { out += CHILLU[matched.c] ?? CONSONANTS[matched.c] + '്'; i = after; continue; }
    out += '്'; i = after;
  }
  return out;
}

/** Transliterate a Manglish sentence into Malayalam script, keeping punctuation. */
export function transliterate(text) {
  return String(text || '').replace(/[A-Za-z]+/g, word => wordToMalayalam(word));
}

export {wordToMalayalam};
