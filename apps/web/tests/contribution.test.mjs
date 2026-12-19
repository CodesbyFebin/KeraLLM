import {test} from 'node:test';
import assert from 'node:assert/strict';
import {correctionRecord,correctionRecords,candidateExport} from '../studio/contribution.mjs';
const metadata = {id:'local-1',now:'2026-12-19T00:00:00.000Z'};
const input = {source:'learn',original:'namaskaram',corrected:'നമസ്കാരം',consent:true};
test('a correction is explicitly local and not training-eligible',()=>{
  const record = correctionRecord(input,metadata);
  assert.equal(record.id,'correction:local-1');
  assert.equal(record.corrected,'നമസ്കാരം');
  assert.equal(record.training_eligible,false);
  assert.equal(record.review_status,'unreviewed');
  assert.equal(record.consent.self_attested_adult_and_rights,true);
});
test('required consent, source, content, and length',()=>{
  for(const patch of [{consent:false},{consent:'true'},{source:'chat'},{original:''},{corrected:' '},{corrected:'x'.repeat(2001)},{corrected:' namaskaram '}]){
    assert.throws(()=>correctionRecord({...input,...patch},metadata));
  }
});
test('export contains correction records only and never implies training permission',()=>{
  const record = correctionRecord(input,metadata);
  assert.equal(correctionRecords([{id:'ecosystem'},record]).length,1);
  const exp = candidateExport([{id:'ecosystem'},{...record,training_eligible:true,review_status:'approved'}]);
  assert.equal(exp.records.length,1);
  assert.equal(exp.records[0].training_eligible,false);
  assert.equal(exp.records[0].review_status,'unreviewed');
});
