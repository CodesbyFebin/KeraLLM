import {test,expect} from '@playwright/test';

test('notebook import is inert; real opaque Python sandbox denies ambient browser capabilities',async({page,context})=>{
 const outside=[];
 context.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:4173/')&&!r.url().startsWith('blob:')&&!r.url().startsWith('data:'))outside.push(r.url());});
 await page.goto('/studio/index.html#lab');
 await expect(page.locator('#settings')).toBeEnabled();
 await page.evaluate(()=>navigator.serviceWorker.ready);
 // A notebook import is data only: no worker/frame before explicit execution.
 const cells=['import js\nimport asyncio\nprint("capabilities", [hasattr(js, name) for name in ("fetch","XMLHttpRequest","indexedDB","localStorage","document","window")])\nawait asyncio.sleep(8)\nprint(sum([7,35]))'];
 const jupyter={nbformat:4,cells:cells.map(source=>({cell_type:'code',source}))};
 const importer=page.locator('#importJupyter');
 await importer.setInputFiles({name:'untrusted.ipynb',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(jupyter))});
 await expect(page.getByRole('textbox',{name:'Python cell 1'})).toHaveValue(cells[0]);
 expect(await page.locator('iframe[title="Isolated Python execution"]').count()).toBe(0);
 await expect(page.locator('#labResult')).toHaveText('Not executed');
 page.on('dialog',d=>d.accept());
 await page.locator('#runNotebook').click();
 const frame=page.locator('iframe[title="Isolated Python execution"]');
 await expect(frame).toHaveAttribute('sandbox','allow-scripts');
 await expect(page.locator('#labOutput')).toContainText('capabilities [False, False, False, False, False, False]',{timeout:90000});
 const sandbox=page.frames().find(f=>f.url()==='about:srcdoc');
 expect(sandbox).toBeTruthy();
 const isolation=await sandbox.evaluate(async()=>{
  const blocked=await fetch('https://example.invalid/notebook-test').then(()=>false,()=>true);
  let parentDOM=false,storage=false;
  try{void parent.document.body;parentDOM=true;}catch{}
  try{localStorage.setItem('notebook-test','notebook-test');storage=true;}catch{}
  return {origin:self.origin,blocked,parentDOM,storage};
 });
 expect(isolation).toEqual({origin:'null',blocked:true,parentDOM:false,storage:false});
 await expect(page.locator('#labResult')).toContainText('Completed',{timeout:90000});
 await expect(page.locator('#labOutput')).toContainText('42');
 await expect(frame).toHaveCount(0);
 expect(outside).toEqual([]);
 await context.setOffline(true);
 await page.reload();
 await page.getByRole('textbox',{name:'Python cell 1'}).fill('print(6*7)');
 await page.locator('#runNotebook').click();
 await expect(page.locator('#labOutput')).toContainText('42',{timeout:90000});
 await expect(frame).toHaveCount(0,{timeout:90000});
 await expect(page.locator('#labResult')).toContainText('Completed',{timeout:90000});
});
