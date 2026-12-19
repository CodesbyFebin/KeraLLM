import {test,expect} from '@playwright/test';
test('KeraLearn records answers offline; KeraCreate stages a genuine engine request',async({page,context})=>{
 await page.goto('/studio/index.html#learn');
 await expect(page.getByRole('heading',{name:/KeraLearn/})).toBeVisible();
 await page.getByRole('button',{name:'Hello',exact:true}).first().click();
 await expect(page.locator('#learnProgress')).toHaveText('1 correct · 1/8 attempted');
 await page.evaluate(()=>navigator.serviceWorker.ready);
 await context.setOffline(true);
 await page.reload();await expect(page.locator('#learnProgress')).toHaveText('1 correct · 1/8 attempted');
 await page.getByRole('button',{name:'KeraCreate',exact:true}).click();
 await page.locator('#createBrief').fill('ഓണം <img src=x onerror=alert(1)>');
 await page.getByRole('button',{name:'Prepare in KeraChat'}).click();
 await expect(page.locator('#prompt')).toHaveValue(/ഓണം <img/);
 await page.locator('#send').click();await expect(page.locator('#notice')).toContainText('Enable model downloads');
});
test('KeraLab runs real CPython WASM on uploaded rows, persists and reruns offline',async({page,context})=>{
 await page.goto('/studio/index.html#lab');await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.locator('#datasetInput').setInputFiles({name:'numbers.jsonl',mimeType:'application/json',buffer:Buffer.from('{"n":7}\n{"n":35}\n')});
 await expect(page.locator('#labDataset')).toContainText('2 rows');
 await page.getByRole('textbox',{name:'Python cell 1'}).fill('total = sum(row["n"] for row in dataset)\nprint("sum", total)');
 await page.getByRole('textbox',{name:'Python cell 2'}).fill('import sys\nprint(sys.implementation.name, total * 2)');
 page.on('dialog',d=>d.accept());
 await page.locator('#runNotebook').click();
 await expect(page.locator('#labResult')).toContainText('Completed',{timeout:80000});
 await expect(page.locator('#labOutput')).toContainText('sum 42');
 await expect(page.locator('#labOutput')).toContainText('cpython 84');
 await page.reload();await expect(page.locator('#labOutput')).toContainText('cpython 84');
 await context.setOffline(true);await page.reload();await expect(page.locator('#labDataset')).toContainText('2 rows');
 await page.getByRole('textbox',{name:'Python cell 2'}).fill('print(total + 1)');
 await page.locator('#runNotebook').click();await expect(page.locator('#labResult')).toContainText('Completed',{timeout:80000});await expect(page.locator('#labOutput')).toContainText('43');
 await page.locator('#settings').click();await page.locator('#clear').click();await page.locator('#close').click();await expect(page.locator('#labDataset')).toContainText('No dataset selected');
});
test('uploaded training evidence and benchmark coverage remain explicitly labeled',async({page})=>{
 await page.goto('/studio/index.html#data');await expect(page.locator('#corpusStats')).toContainText('321 documents');await expect(page.locator('#datasetRegistry')).toContainText('Not acquired');
 await page.getByRole('button',{name:'KeraTrain',exact:true}).click();await expect(page.getByText('GPU training has not been executed.',{exact:false})).toBeVisible();
 await page.getByRole('button',{name:'KeraBench',exact:true}).click();await expect(page.locator('#benchSummary')).toContainText('104 total items');await expect(page.locator('#benchSummary')).toContainText('84 missing');await expect(page.locator('#benchSummary')).toContainText('no verified model leaderboard');await expect(page.locator('#benchRows')).toContainText('Not scored');await expect(page.locator('#benchMetrics')).toContainText('BLEU 0.6308');
 await page.getByRole('button',{name:'KeraVoice',exact:true}).click();await expect(page.getByText('each start requires consent',{exact:false})).toBeVisible();
});
test('CSV and Jupyter import do not execute code until requested',async({page})=>{
 await page.goto('/studio/index.html#lab');
 await page.locator('#datasetInput').setInputFiles({name:'local.csv',mimeType:'text/csv',buffer:Buffer.from('name,n\nകേരളം,5\nകൊച്ചി,8\n')});
 await expect(page.locator('#labDataset')).toContainText('2 rows');
 await page.locator('#importJupyter').setInputFiles({name:'external.ipynb',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({nbformat:4,cells:[{cell_type:'code',source:['print(sum(int(r["n"]) for r in dataset))'],outputs:[{'text/html':'<img src=x onerror=alert(1)>'}]}]}))});
 await expect(page.getByRole('textbox',{name:'Python cell 1'})).toHaveValue(/sum/);
 await expect(page.locator('#labResult')).toHaveText('Not executed');
 await expect(page.locator('#labOutput img')).toHaveCount(0);
 const download=page.waitForEvent('download');await page.locator('#exportJupyter').click();expect((await download).suggestedFilename()).toBe('kerallm.ipynb');
 page.on('dialog',d=>d.accept());await page.locator('#runNotebook').click();await expect(page.locator('#labResult')).toContainText('Completed',{timeout:80000});await expect(page.locator('#labOutput')).toContainText('13');
});
