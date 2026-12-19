import {test,expect} from '@playwright/test';

test('Cowork project, skills, tasks persist offline and clear; cloud fails closed',async({page,context})=>{
 await page.goto('/studio/index.html#cowork');await expect(page.locator('#settings')).toBeEnabled();
 await expect(page.getByRole('heading',{name:/Cowork/})).toBeVisible();
 const project=page.locator('#cw-projects-form');
 await project.locator('[name=name]').fill('കേരളം');await project.locator('[name=body]').fill('<img src=x onerror=alert(1)> Write Malayalam.');await project.locator('button').click();
 await expect(page.locator('#cw-projects-list')).toContainText('Write Malayalam.');await expect(page.locator('#cw-projects-list img')).toHaveCount(0);
 await page.locator('[data-tab=skills]').click();const skill=page.locator('#cw-skills-form');await skill.locator('[name=name]').fill('Translation');await skill.locator('[name=body]').fill('Translate into Malayalam.');await skill.locator('button').click();await expect(page.locator('#cw-skills-list')).toContainText('Translation');
 await page.locator('[data-tab=tasks]').click();const task=page.locator('#cw-tasks-form');await task.locator('[name=name]').fill('Local job');await task.locator('[name=body]').fill('Say hello');await task.locator('[name=due]').fill('2025-01-01T10:00');await task.locator('button').click();await expect(page.locator('#cw-tasks-list')).toContainText('pending');await page.getByRole('button',{name:'Run locally now'}).click();await expect(page.locator('#coworkStatus')).toContainText('Enable model downloads');
 await page.locator('[data-tab=connectors]').click();await page.locator('#cw-connect').click();await expect(page.locator('#cw-connect-status')).toContainText('Enable cloud consent');
 await page.evaluate(()=>navigator.serviceWorker.ready);await context.setOffline(true);await page.reload();await expect(page.locator('#cw-projects-list')).toContainText('കേരളം');
 await page.locator('#cw-projects-list').getByRole('button',{name:'Use in KeraChat'}).click();await expect(page.locator('#prompt')).toHaveValue('<img src=x onerror=alert(1)> Write Malayalam.');
 await page.setViewportSize({width:390,height:844});await page.goto('/studio/index.html#document');await expect(page.getByRole('heading',{name:/Document AI/})).toBeVisible();await page.locator('#cw-search-doc').click();await expect(page.locator('#cw-doc-status')).toContainText('Enter a search query');
 await page.goto('/studio/index.html#token');await expect(page.getByRole('heading',{name:'Token Factory',exact:true})).toBeVisible();await page.locator('#cw-token-input').fill('മലയാളം');await page.locator('#cw-token-go').click();await expect(page.locator('#cw-token-status')).toContainText('Enable browser model downloads');
 await page.locator('#drawer').click();await page.locator('#settings').click();page.on('dialog',d=>d.accept());await page.locator('#clear').click();await page.locator('#close').click();await page.goto('/studio/index.html#cowork');await expect(page.locator('#cw-projects-list')).toContainText('No saved projects');
});

test('Token Factory uses an actual locally trained BPE tokenizer offline',async({page,context})=>{
 const {readFileSync}=await import('node:fs');const fixture=new URL('./fixtures/tokenizer.json',import.meta.url);const expected=JSON.parse(readFileSync(new URL('./fixtures/tokenizer-expected.json',import.meta.url),'utf8'));
 await page.goto('/studio/index.html#token');await expect(page.locator('#settings')).toBeEnabled();await page.evaluate(()=>navigator.serviceWorker.ready);
 await context.setOffline(true);await page.reload();await page.locator('#cw-token-file').setInputFiles(fixture.pathname);await page.locator('#cw-token-input').fill(expected.text);await page.locator('#cw-token-go').click();
 await expect(page.locator('#cw-token-status')).toContainText('Measured with the selected tokenizer');
 const result=JSON.parse(await page.locator('#cw-token-result').textContent());expect(result.ids).toEqual(expected.ids);expect(result.tokens).toBe(expected.ids.length);
});

test('real scheduled task generates with imported GGUF offline',async({page,context})=>{
 test.skip(!process.env.KERALLM_GGUF_PATH,'Requires actual GGUF weights');
 await page.goto('/studio/index.html#cowork');await expect(page.locator('#settings')).toBeEnabled();await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.locator('#settings').click();await page.locator('#gguf').setInputFiles(process.env.KERALLM_GGUF_PATH);page.once('dialog',d=>d.accept());await page.locator('#saveGGUF').click();await expect(page.locator('#ggufStatus')).toContainText('Saved locally');await page.locator('#close').click();
 await page.locator('[data-tab=tasks]').click();const task=page.locator('#cw-tasks-form');await task.locator('[name=name]').fill('Offline generation');await task.locator('[name=body]').fill('Name one fruit in one sentence.');await task.locator('[name=due]').fill('2025-01-01T10:00');await task.locator('button').click();await expect(page.locator('#cw-tasks-list')).toContainText('pending');await context.setOffline(true);await page.reload();await page.locator('[data-tab=tasks]').click();
 await page.locator('#cw-auto').check();await expect(page.locator('#cw-tasks-list')).toContainText(/completed|failed/,{timeout:165000});await expect(page.locator('#cw-tasks-list')).toContainText('completed');const output=await page.locator('#cw-tasks-list pre').textContent();expect(output.trim().length).toBeGreaterThan(0);await page.reload();await page.locator('[data-tab=tasks]').click();await expect(page.locator('#cw-tasks-list pre')).toHaveText(output);
});

test('speech and cloud document controls fail closed without consent and preserve offline UI',async({page,context})=>{
 await page.goto('/studio/index.html#sarvam');await expect(page.locator('#settings')).toBeEnabled();
 await page.locator('#sarvamMode').selectOption('translit');
 await page.locator('#sarvamSpeaker').selectOption('neha');await page.locator('#sarvamStyle').selectOption('0.85');
 await expect(page.locator('#sarvamPace')).toHaveValue('0.85');
 await page.locator('#sarvamText').fill('മലയാളം');await page.locator('#sarvamSpeak').click();
 await expect(page.locator('#cw-sarvam-status')).toContainText('Enable cloud consent');
 await expect(page.locator('#sarvamDownloadAudio')).toBeDisabled();
 await page.goto('/studio/index.html#document');await expect(page.locator('#cw-cloud-list')).toBeVisible();
 await page.locator('#cw-cloud-list').click();await expect(page.locator('#cw-cloud-status')).toContainText('Enable cloud consent');
 await expect(page.locator('#cw-ocr-index')).toBeDisabled();await expect(page.locator('#cw-xlsx')).toBeDisabled();await expect(page.locator('#cw-pdf')).toBeDisabled();
 await page.evaluate(()=>navigator.serviceWorker.ready);await context.setOffline(true);await page.reload();
 await expect(page.locator('#cw-index')).toBeVisible();await expect(page.locator('#cw-cloud-list')).toBeVisible();
});
