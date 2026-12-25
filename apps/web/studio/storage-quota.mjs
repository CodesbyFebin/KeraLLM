/** Storage quota detection for local model caches (Cache API / IndexedDB).
 *
 * Browsers grant a per-origin quota; the Cache API throws QuotaExceededError when
 * it is exhausted, which silently prevents a downloaded model from persisting
 * for offline use. These helpers report the quota before a download and classify
 * quota failures so the UI can tell the user what happened.
 */

export function quotaReport({quota = 0, usage = 0} = {}, requiredBytes = 0) {
  const available = Math.max(0, quota - usage);
  return {quota, usage, available, requiredBytes, enough: available >= requiredBytes};
}

export async function storageQuota(requiredBytes = 0, storage = globalThis.navigator?.storage) {
  if (!storage?.estimate) return {supported: false, enough: false, requiredBytes};
  try {
    const {quota = 0, usage = 0} = await storage.estimate();
    const persisted = storage.persisted ? await storage.persisted() : false;
    return {supported: true, persisted, ...quotaReport({quota, usage}, requiredBytes)};
  } catch {
    return {supported: false, enough: false, requiredBytes};
  }
}

export async function requestPersistentStorage(storage = globalThis.navigator?.storage) {
  try {
    if (storage?.persisted && (await storage.persisted())) return true;
    if (storage?.persist) return await storage.persist();
    return false;
  } catch {
    return false;
  }
}

export function quotaFailure(error) {
  return !!error && (error.name === 'QuotaExceededError' || /quota/i.test(String(error.message || error)));
}

export function quotaMessage(report) {
  const mb = n => Math.round(n / 1048576);
  if (!report?.supported) return 'Browser storage estimate is unavailable; a large model may not persist offline.';
  if (report.enough) return '';
  return `Not enough browser storage for this model (${mb(report.available)} MB available, ${mb(report.requiredBytes)} MB needed). Free space or allow persistent storage, then retry.`;
}
