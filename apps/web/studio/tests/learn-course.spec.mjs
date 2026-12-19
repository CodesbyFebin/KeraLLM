import {test,expect} from '@playwright/test';

test('78 uploaded script items, real bundled audio, persistence and offline course',async({page,context})=>{
 test.setTimeout(75000);page.setDefaultTimeout(10000);
 await page.goto('/studio/index.html#learn');
 await page.waitForFunction(()=>!!navigator.serviceWorker.controller,{},{timeout:30000});
 await page.getByRole('link',{name:'Open the complete 78-item KeraLearn course'}).click();
 await expect(page.locator('#selftest')).toHaveText('self-test: 13/13 passed');
 await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.waitForFunction(()=>navigator.serviceWorker.controller!==null,{},{timeout:30000});
 await context.setOffline(true);
 await page.reload();
 await expect(page.locator('#selftest')).toHaveText('self-test: 13/13 passed');
 console.log('Offline lesson self-test passed; decoding all clips');
 const decoded=await page.evaluate(async()=>{
  const groups=await (await fetch('lesson-data/alphabet.json')).json();
  const ac=new AudioContext({sampleRate:24000});let clips=0,total=0;
  try{
   for(const group of Object.values(groups))for(const item of group){
    const response=await fetch('lesson-data/audio/'+item.clipKey+'.mp3');
    if(!response.ok)throw Error('Missing clip '+item.clipKey);
    const bytes=await response.arrayBuffer();const sound=await Promise.race([ac.decodeAudioData(bytes),new Promise((_,reject)=>setTimeout(()=>reject(Error('Audio decode timed out '+item.clipKey)),10000))]);
    if(!sound.length||!sound.duration)throw Error('Empty clip '+item.clipKey);
    clips++;total+=sound.duration;
   }
   return {clips,total,groups:Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.length]))};
  }finally{await ac.close();}
 });
 console.log('Decoded bundled clips:',decoded.clips);
 expect(decoded.groups).toEqual({vowels:13,marks:2,consonants:36,chillu:6,conjuncts:21});
 expect(decoded.clips).toBe(78);expect(decoded.total).toBeGreaterThan(78);
 await page.getByRole('button',{name:/Conjuncts/}).click();
 await expect(page.locator('.kr-letter')).toHaveCount(21);
 await page.locator('.kr-letter').first().click();
 await page.getByRole('button',{name:'🔊 Hear it'}).click();
 await expect(page.locator('#audioStatus')).toContainText('Playing bundled Malayalam audio');
 await expect.poll(()=>page.evaluate(()=>Object.values(JSON.parse(localStorage.getItem('kerallm-learn-v1')).letters).some(v=>v.heard>0))).toBe(true);
 console.log('Audio played, listen persisted');
 await page.getByRole('button',{name:'Mark as learned'}).click();
 await page.reload();
 await page.getByRole('button',{name:/Conjuncts/}).click();
 await expect(page.locator('.kr-letter.known')).toHaveCount(1);
 await page.getByRole('button',{name:/Progress/}).click();
 await expect(page.locator('.kr-stat').first()).toContainText('1/78');
 console.log('Progress persisted after reload');
 await page.setViewportSize({width:390,height:844});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 const exported=page.waitForEvent('download',{timeout:10000});await page.getByRole('button',{name:'Export progress'}).click();
 expect((await exported).suggestedFilename()).toBe('kerallm-learn-progress.json');
 console.log('Progress export downloaded');
 await page.locator('.kr-back').click();
 await expect(page.getByRole('heading',{name:/KeraLearn/})).toBeVisible();
 console.log('Offline Studio back navigation works');
 await page.locator('#drawer').click();
 await page.locator('#settings').click();
 page.once('dialog',d=>d.accept());await page.locator('#clear').click();
 await expect.poll(()=>page.evaluate(()=>localStorage.getItem('kerallm-learn-v1'))).toBe(null);
});

test('real Manglish conversion and quiz records results without any API',async({page,context})=>{
 await page.goto('/studio/learn/index.html');
 await expect(page.locator('#selftest')).toHaveText('self-test: 13/13 passed');
 await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.waitForFunction(()=>navigator.serviceWorker.controller!==null,{},{timeout:30000});
 await context.setOffline(true);
 await page.getByRole('button',{name:/Manglish/}).click();
 await page.locator('textarea').fill('njan innu veetil varam');
 await expect(page.locator('.kr-translit-out')).toHaveText('ഞാൻ ഇന്ന് വീട്ടിൽ വരാം');
 await page.getByRole('button',{name:/Quiz/}).click();
 const types=new Set();
 for(let i=0;i<8;i++){
  const q=await page.evaluate(()=>window.KeraLearn.state.quiz.questions[window.KeraLearn.state.quiz.index]);
  types.add(q.type);
  await page.getByRole('button',{name:q.answer,exact:true}).click();
  await expect(page.locator('.kr-feedback')).toContainText('Correct!');
  await page.getByRole('button',{name:i===7?'Finish quiz':'Next Question →'}).click();
 }
 expect(types.size).toBe(4);
 await expect(page.locator('#view')).toContainText('Quiz finished — 8/8');
 await page.reload();
 await page.getByRole('button',{name:/Progress/}).click();
 await expect(page.locator('#view')).toContainText('8 answered');
 await expect(page.locator('#view')).toContainText('100%');
});
