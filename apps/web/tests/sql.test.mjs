import test from 'node:test';
import assert from 'node:assert/strict';
import {datasetToArrow,boundedSelect} from '../studio/sql-core.mjs';
test('Arrow typed conversion handles Malayalam, missing cells and nested mixed values',()=>{
 const t=datasetToArrow([{district:'കേരളം',score:3,meta:{a:1},pass:true},{district:'കൊച്ചി',score:7,meta:'raw'}]);
 assert.equal(t.numRows,2);
 assert.equal(t.getChild('score').get(0),3);
 assert.equal(t.getChild('district').get(0),'കേരളം');
 assert.equal(t.getChild('meta').get(0),'{"a":1}');
 assert.equal(t.getChild('pass').get(1),null);
 assert.throws(()=>datasetToArrow([{A:1,a:2}]),/unique/);
 assert.throws(()=>datasetToArrow([{n:Infinity}]),/Non-finite/);
});
test('SQL boundary accepts one bounded relational query, rejects other statement forms',()=>{
 assert.equal(boundedSelect('SELECT 1;'),'SELECT * FROM (SELECT 1) AS kerallm_result LIMIT 201');
 assert.throws(()=>boundedSelect("INSTALL httpfs"),/one SELECT/);
 assert.throws(()=>boundedSelect("SELECT 1; SELECT 2"),/one SELECT/);
 assert.throws(()=>datasetToArrow([]),/Import/);
});
