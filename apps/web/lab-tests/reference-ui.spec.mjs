import {test,expect} from '@playwright/test';

test('reference dashboard uses real module routes and fits desktop and mobile',async({page})=>{
 await page.setViewportSize({width:1280,height:800});
 await page.goto('/');
 await expect(page.getByRole('heading',{level:1,name:/KeraLLM/})).toBeVisible();
 const core=page.getByRole('region',{name:'Core modules'});
 await expect(core.locator('.eco-module')).toHaveCount(8);
 const layout=await page.evaluate(()=>({
  columns:getComputedStyle(document.querySelector('.eco-module-grid')).gridTemplateColumns.split(' ').length,
  bg:getComputedStyle(document.querySelector('.ecosystem-layout')).backgroundColor,
  active:getComputedStyle(document.querySelector('.eco-active')).backgroundColor,
  wide:document.documentElement.scrollWidth>innerWidth,
 }));
 expect(layout).toEqual({columns:4,bg:'rgb(4, 34, 43)',active:'rgb(184, 230, 46)',wide:false});
 const motif=await page.locator('.eco-vision-motif').evaluate(el=>({size:parseFloat(getComputedStyle(el).fontSize),color:getComputedStyle(el).color}));
 expect(motif.size).toBeGreaterThanOrEqual(54);
 expect(motif.color).toBe('rgb(184, 230, 46)');
 await page.screenshot({path:test.info().outputPath('desktop.png'),fullPage:false});
 await page.setViewportSize({width:390,height:844});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 expect(await core.locator('.eco-module-grid').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length)).toBe(2);
 await page.screenshot({path:test.info().outputPath('mobile.png'),fullPage:false});
 await core.getByRole('link',{name:/KeraLearn/}).click();
 await expect(page.locator('#selftest')).toHaveText('self-test: 13/13 passed');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 await page.screenshot({path:test.info().outputPath('learn-mobile.png'),fullPage:false});
});

test('tour links open authenticated KeraLab datasets and competitions without bypassing access control',async({page})=>{
 await page.goto('/');
 await page.getByRole('link',{name:'Ecosystem tour'}).click();
 await expect(page.getByRole('heading',{name:'Ecosystem tour'})).toBeVisible();
 await page.getByRole('button',{name:'Tour frame 13: Datasets'}).click();
 await page.getByRole('link',{name:'Open Datasets'}).click();
 await expect(page.getByRole('heading',{level:1,name:'Datasets'})).toBeVisible();
 await expect(page.getByRole('heading',{name:'Connect to your workspace'})).toBeVisible();
 await expect(page.getByRole('heading',{name:'My datasets'})).not.toBeVisible();
 await page.getByLabel('Access token').fill('a'.repeat(40));
 await page.getByRole('button',{name:'Connect',exact:true}).click();
 await expect(page.getByRole('heading',{name:'My datasets'})).toBeVisible();
 await page.goto('/studio/tour/index.html');
 await page.getByRole('button',{name:'Tour frame 14: Competitions'}).click();
 await page.getByRole('link',{name:'Open Competitions'}).click();
 await expect(page.getByRole('heading',{level:1,name:'Competitions'})).toBeVisible();
 await expect(page.getByRole('heading',{name:'Connect to your workspace'})).toBeVisible();
 await page.getByLabel('Access token').fill('a'.repeat(40));
 await page.getByRole('button',{name:'Connect',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Published competitions'})).toBeVisible();
});
