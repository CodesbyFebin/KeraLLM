import test from 'node:test';
import assert from 'node:assert/strict';
import {transliterate} from '../studio/transliterate.mjs';

test('Manglish sentences become Malayalam script with punctuation kept', () => {
  assert.equal(transliterate('Njan innu schoolil poyi.'), 'ഞാൻ ഇന്ന് സ്കൂളിൽ പോയി.');
  assert.equal(transliterate('Ente peru Anu.'), 'എന്റെ പേര് അനു.');
  assert.equal(transliterate('Achan oru pusthakam vangi.'), 'അച്ഛൻ ഒരു പുസ്തകം വാങ്ങി.');
  assert.equal(transliterate('Avanu randu sahodaranmar undu.'), 'അവന് രണ്ട് സഹോദരന്മാർ ഉണ്ട്.');
});

test('unknown words fall back to character rules', () => {
  const out = transliterate('Njan oru kavitha ezhuthi.');
  assert.match(out, /^[\u0D00-\u0D7F\s.]+$/);
  assert.ok(out.includes('കവിത'));
});

test('non-letter text is left alone', () => {
  assert.equal(transliterate('123 + 456'), '123 + 456');
  assert.equal(transliterate(''), '');
});
