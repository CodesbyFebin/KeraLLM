import {test} from 'node:test';
import assert from 'node:assert/strict';
import {parseCSV,toJupyter,fromJupyter} from '../studio/lab-data.mjs';
test('parse quoted Malayalam CSV, newline, escaped quotes and hostile keys',()=>{
 const r=parseCSV('name,note,__proto__\r\n"കേരളം","line 1\nline ""2""",x\r\n');
 assert.equal(r[0].name,'കേരളം');assert.equal(r[0].note,'line 1\nline "2"');assert.equal(r[0].__proto__,'x');
 assert.throws(()=>parseCSV('a,a\n1,2'));assert.throws(()=>parseCSV('a,b\n1'));assert.throws(()=>parseCSV('a\n"invalid'));
});
test('Jupyter export and import preserves Python source, ignores rendered output',()=>{
 const cells=['print("മലയാളം")\n','a=42'];
 const notebook=toJupyter(cells);
 notebook.cells[0].outputs=[{data:{'text/html':'<script>danger</script>'}}];
 assert.deepEqual(fromJupyter(notebook),cells);assert.throws(()=>fromJupyter({nbformat:3,cells:[]}));
});
