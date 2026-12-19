/* Manglish (Romanised Malayalam) → Malayalam script.
 *
 * The same rule table and lexicon as kerallm-train/datasets/pipelines/manglish.py,
 * so a learner practising here sees exactly what the training pipeline produces.
 *
 * It is a transliterator, not a translator: common function words are correct,
 * rare words go through letter rules and can be wrong. The UI says so.
 */
(function (global) {
  'use strict';

  var DIGRAPHS = [
    ['chh', 'ഛ'], ['kh', 'ഖ'], ['gh', 'ഘ'], ['jh', 'ഝ'], ['th', 'ത'],
    ['dh', 'ധ'], ['ph', 'ഫ'], ['bh', 'ഭ'], ['ssh', 'ഷ'], ['sh', 'ശ'],
    ['ss', 'സ്സ്'], ['zh', 'ഴ'], ['nj', 'ഞ'], ['ng', 'ങ്ങ'], ['nk', 'ങ്ക'],
    ['nd', 'ന്ദ'], ['nt', 'ന്ത'], ['mp', 'മ്പ'], ['mb', 'മ്പ'], ['kk', 'ക്ക'],
    ['tt', 'റ്റ'], ['pp', 'പ്പ'], ['ll', 'ള്ള'], ['mm', 'മ്മ'], ['nn', 'ന്ന'],
    ['rr', 'റ്റ'], ['ch', 'ച'], ['j', 'ജ'], ['y', 'യ'], ['v', 'വ'], ['w', 'വ']
  ];

  var VOWELS = {
    a: ['', 'അ'], aa: ['ാ', 'ആ'], A: ['ാ', 'ആ'],
    i: ['ി', 'ഇ'], ee: ['ീ', 'ഈ'], ii: ['ീ', 'ഈ'],
    u: ['ു', 'ഉ'], oo: ['ൂ', 'ഊ'], uu: ['ൂ', 'ഊ'],
    e: ['െ', 'എ'], E: ['േ', 'ഏ'], ae: ['േ', 'ഏ'],
    ai: ['ൈ', 'ഐ'], o: ['ൊ', 'ഒ'], O: ['ോ', 'ഓ'], au: ['ൗ', 'ഔ']
  };

  var CONSONANTS = {
    k: 'ക', g: 'ഗ', c: 'ക', j: 'ജ', T: 'ട', D: 'ഡ', N: 'ണ', t: 'ത', d: 'ദ',
    n: 'ന', p: 'പ', b: 'ബ', m: 'മ', y: 'യ', r: 'ര', l: 'ല', L: 'ള', v: 'വ',
    s: 'സ', h: 'ഹ', f: 'ഫ', z: 'സ', x: 'ക്സ്', q: 'ക'
  };

  var LEXICON = {
    njan: 'ഞാൻ', njaan: 'ഞാൻ', ente: 'എന്റെ', entey: 'എന്റെ',
    nee: 'നീ', ningal: 'നിങ്ങൾ', avan: 'അവൻ', aval: 'അവൾ', avar: 'അവർ',
    athu: 'അത്', ithu: 'ഇത്', ella: 'എല്ലാ', und: 'ഉണ്ട്', illa: 'ഇല്ല',
    alla: 'അല്ല', aanu: 'ആണ്', anu: 'ആണ്', aano: 'ആണോ', entha: 'എന്താ',
    enth: 'എന്ത്', engane: 'എങ്ങനെ', evide: 'എവിടെ', eppol: 'എപ്പോൾ',
    innu: 'ഇന്ന്', innale: 'ഇന്നലെ', naale: 'നാളെ', varam: 'വരാം',
    pokam: 'പോകാം', cheyyam: 'ചെയ്യാം', sheri: 'ശരി', sheriyanu: 'ശരിയാണ്',
    nandi: 'നന്ദി', veedu: 'വീട്', vittu: 'വീട്ടിൽ', veetil: 'വീട്ടിൽ',
    kerala: 'കേരളം', keralam: 'കേരളം', keralathil: 'കേരളത്തിൽ',
    malayalam: 'മലയാളം', malayalathil: 'മലയാളത്തിൽ', vellam: 'വെള്ളം',
    chaya: 'ചായ', kaapi: 'കാപ്പി', paisa: 'പൈസ', mazha: 'മഴ',
    peyyunnu: 'പെയ്യുന്നു', vishesham: 'വിശേഷം', sugham: 'സുഖം',
    sukhamaanu: 'സുഖമാണ്', nattil: 'നാട്ടിൽ', nadu: 'നാട്', oru: 'ഒരു',
    chila: 'ചില', ellam: 'എല്ലാം', koode: 'കൂടെ', koodi: 'കൂടി',
    pinne: 'പിന്നെ', ippol: 'ഇപ്പോൾ', kazhinju: 'കഴിഞ്ഞു',
    thudangi: 'തുടങ്ങി', theerum: 'തീരും', nalla: 'നല്ല', nallathu: 'നല്ലത്',
    valare: 'വളരെ', kurachu: 'കുറച്ച്', venam: 'വേണം', tharamo: 'തരാമോ',
    parayu: 'പറയൂ', parayam: 'പറയാം', manasilayi: 'മനസ്സിലായി',
    office: 'ഓഫീസ്', school: 'സ്കൂൾ', bus: 'ബസ്', train: 'ട്രെയിൻ'
  };

  var CHILLU = { 'ന': 'ൻ', 'ര': 'ർ', 'ല': 'ൽ', 'ള': 'ൾ', 'ണ': 'ൺ', 'ക': 'ൿ' };
  var WORD_RE = /[A-Za-z]+(?:'[A-Za-z]+)?/g;

  function takeVowel(word, i) {
    var multi = ['ai', 'au', 'aa', 'ee', 'ii', 'oo', 'uu', 'ae'];
    for (var m = 0; m < multi.length; m++) {
      if (word.startsWith(multi[m], i)) return [VOWELS[multi[m]][0], multi[m].length];
    }
    if (i < word.length && Object.prototype.hasOwnProperty.call(VOWELS, word[i])) {
      return [VOWELS[word[i]][0], 1];
    }
    return [null, 0];
  }

  function transliterateWord(word) {
    var lower = word.toLowerCase();
    if (Object.prototype.hasOwnProperty.call(LEXICON, lower)) return LEXICON[lower];

    var out = '';
    var i = 0;
    while (i < lower.length) {
      var matched = false;
      for (var d = 0; d < DIGRAPHS.length; d++) {
        var src = DIGRAPHS[d][0];
        if (lower.startsWith(src, i)) {
          out += DIGRAPHS[d][1];
          i += src.length;
          var v = takeVowel(lower, i);
          if (v[0] !== null) { out += v[0]; i += v[1]; } else { out += '\u0d4d'; }
          matched = true;
          break;
        }
      }
      if (matched) continue;

      var ch = lower[i];
      if (Object.prototype.hasOwnProperty.call(CONSONANTS, ch)) {
        out += CONSONANTS[ch];
        i++;
        var v2 = takeVowel(lower, i);
        if (v2[0] !== null) { out += v2[0]; i += v2[1]; } else { out += '\u0d4d'; }
      } else if (Object.prototype.hasOwnProperty.call(VOWELS, ch)) {
        out += VOWELS[ch][1];
        i++;
      } else {
        out += ch;
        i++;
      }
    }

    // word-final m is the anusvara; a final bare virama is a chillu
    if (out.length >= 2 && out.slice(-2) === 'മ\u0d4d') {
      out = out.slice(0, -2) + '\u0d02';
    } else if (out.length >= 3 && out.slice(-1) === '\u0d4d') {
      var consonant = out.slice(-2, -1);
      out = out.slice(0, -2) + (CHILLU[consonant] || consonant + '\u0d4d');
    }
    return out;
  }

  function transliterate(text) {
    return String(text || '').replace(WORD_RE, function (w) { return transliterateWord(w); });
  }

  function selfTest() {
    var out = [];
    function check(name, ok, detail) { out.push({ name: name, ok: !!ok, detail: detail }); }

    var cases = [
      ['njan innu veetil varam', 'ഞാൻ ഇന്ന് വീട്ടിൽ വരാം'],
      ['keralathil mazha peyyunnu', 'കേരളത്തിൽ മഴ പെയ്യുന്നു'],
      ['sheriyanu, nandi', 'ശരിയാണ്, നന്ദി'],
      ['vishesham parayu', 'വിശേഷം പറയൂ']
    ];
    cases.forEach(function (c) {
      var got = transliterate(c[0]);
      check('transliterate "' + c[0].split(' ')[0] + '…"', got === c[1], got);
    });

    check('unknown word still produces script',
      /[\u0d00-\u0d7f]/.test(transliterate('kadalinakkare')), transliterate('kadalinakkare'));
    check('empty input is empty', transliterate('') === '');
    check('latin punctuation survives', transliterate('nandi!').indexOf('!') > -1);
    return out;
  }

  global.Manglish = { transliterate: transliterate, selfTest: selfTest, LEXICON_SIZE: Object.keys(LEXICON).length };
})(typeof window !== 'undefined' ? window : globalThis);
