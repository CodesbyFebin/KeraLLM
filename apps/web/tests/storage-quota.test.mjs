import test from 'node:test';
import assert from 'node:assert/strict';
import {quotaReport, storageQuota, requestPersistentStorage, quotaFailure, quotaMessage} from '../studio/storage-quota.mjs';

test('quotaReport computes available space and sufficiency', () => {
  assert.deepEqual(quotaReport({quota: 1000, usage: 200}, 500), {quota: 1000, usage: 200, available: 800, requiredBytes: 500, enough: true});
  assert.equal(quotaReport({quota: 1000, usage: 900}, 500).enough, false);
  assert.equal(quotaReport({quota: 1000, usage: 5000}, 1).available, 0);
});

test('storageQuota reads estimate and persisted state', async () => {
  const storage = {estimate: async () => ({quota: 1024, usage: 512}), persisted: async () => true};
  const report = await storageQuota(256, storage);
  assert.equal(report.supported, true);
  assert.equal(report.available, 512);
  assert.equal(report.enough, true);
  assert.equal(report.persisted, true);
});

test('storageQuota fails closed when the browser cannot estimate', async () => {
  const report = await storageQuota(1024, {estimate: async () => { throw new Error('denied'); }});
  assert.deepEqual(report, {supported: false, enough: false, requiredBytes: 1024});
  assert.equal((await storageQuota(1, undefined)).supported, false);
});

test('requestPersistentStorage asks once when not already persisted', async () => {
  let asked = 0;
  const storage = {persisted: async () => false, persist: async () => { asked += 1; return true; }};
  assert.equal(await requestPersistentStorage(storage), true);
  assert.equal(asked, 1);
  const already = {persisted: async () => true, persist: async () => { throw Error('should not be called'); }};
  assert.equal(await requestPersistentStorage(already), true);
});

test('quotaFailure classifies Cache API quota errors only', () => {
  const quota = new Error('Quota exceeded.');
  quota.name = 'QuotaExceededError';
  assert.equal(quotaFailure(quota), true);
  assert.equal(quotaFailure(new TypeError('Failed to fetch')), false);
  assert.equal(quotaFailure(null), false);
});

test('quotaMessage reports megabytes and stays empty when enough', () => {
  assert.equal(quotaMessage({supported: true, enough: true, available: 1, requiredBytes: 1}), '');
  const text = quotaMessage({supported: true, enough: false, available: 60 * 1048576, requiredBytes: 200 * 1048576});
  assert.match(text, /60 MB available/);
  assert.match(text, /200 MB needed/);
  assert.match(quotaMessage({supported: false}), /unavailable/);
});
