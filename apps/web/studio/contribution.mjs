// The receipt records a local self-attestation, not verified rights or training consent.
export const PREFIX = 'correction:';
export const CONSENT_VERSION = 'local-correction-v1';
export const SOURCES = Object.freeze(['learn', 'create', 'voice', 'other']);
export function correctionRecord(input, {id, now}) {
  if (input.consent !== true) throw Error('Explicit consent is required.');
  if (!SOURCES.includes(input.source)) throw Error('Choose a supported correction source.');
  if (typeof id !== 'string' || !id || !Number.isFinite(Date.parse(now))) throw Error('Invalid receipt metadata.');
  if (typeof input.original !== 'string' || typeof input.corrected !== 'string') throw Error('Both text fields are required.');
  const original = input.original.trim();
  const corrected = input.corrected.trim();
  if (!original || !corrected || original.length > 2000 || corrected.length > 2000) throw Error('Each text field must contain 1–2,000 characters.');
  if (original.normalize('NFC') === corrected.normalize('NFC')) throw Error('The corrected text must differ.');
  return {
    id: PREFIX + id, schema_version: 1, source: input.source, original, corrected,
    created_at: now, consent: {version: CONSENT_VERSION, scope: 'local draft and deliberate manual export only', self_attested_adult_and_rights: true},
    review_status: 'unreviewed', training_eligible: false
  };
}
export function correctionRecords(workspace) {
  return workspace.filter(r => typeof r.id === 'string' && r.id.startsWith(PREFIX))
    .sort((a,b) => b.created_at.localeCompare(a.created_at));
}
export function candidateExport(records) {
  return {schema_version: 1, purpose: 'unreviewed local drafts; not authorized for training', records: correctionRecords(records).map(r => ({...r, training_eligible:false, review_status:'unreviewed'}))};
}
