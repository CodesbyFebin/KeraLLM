import test from 'node:test';
import assert from 'node:assert/strict';
import {detectTask, route, conversionInput} from '../studio/router.mjs';

test('task detection picks the transliteration engine only for conversion requests', () => {
  assert.equal(detectTask('ഇനിപ്പറയുന്ന മംഗ്ലീഷ് വാക്യം മലയാളം ലിപിയിൽ എഴുതുക: Njan innu poyi.'), 'transliterate');
  assert.equal(detectTask('Convert to Malayalam script: Njan innu poyi.'), 'transliterate');
  assert.equal(detectTask('Translate to Malayalam: The cat is on the table.'), 'translate');
  assert.equal(detectTask('What is the capital of Kerala?'), 'chat');
});

test('routing is hardware-aware for model tasks', () => {
  assert.deepEqual(route('Translate to Malayalam: Hello', {}), {task: 'translate', engine: 'transformers', dedicated: false});
  assert.equal(route('Hello', {webgpu: true}).engine, 'webllm');
  assert.equal(route('Hello', {gguf: true}).engine, 'wllama');
  assert.equal(route('Hello', {webgpu: true, gguf: true}).engine, 'webllm');
  assert.equal(route('ഇനിപ്പറയുന്ന മംഗ്ലീഷ് വാക്യം മലയാളം ലിപിയിൽ എഴുതുക: Njan innu poyi.', {webgpu: true}).engine, 'keramanglish');
});

test('a dedicated translation engine takes translate prompts when available', () => {
  assert.deepEqual(route('Translate to Malayalam: Hello', {translate: true}), {task: 'translate', engine: 'keratranslate', dedicated: true});
  assert.equal(route('Translate to Malayalam: Hello', {translate: true, webgpu: true}).engine, 'keratranslate');
  assert.equal(route('Hello', {translate: true}).engine, 'transformers');
});

test('conversionInput extracts the sentence after the instruction', () => {
  assert.equal(conversionInput('ഇനിപ്പറയുന്ന മംഗ്ലീഷ് വാക്യം മലയാളം ലിപിയിൽ എഴുതുക: Njan innu poyi.'), 'Njan innu poyi.');
});
