import {test,expect} from '@playwright/test';

test('teal/lime reference theme retains real module controls and measured coverage',async({page})=>{
 test.setTimeout(60000);page.setDefaultTimeout(10000);
 await page.goto('/studio/index.html#bench');
 await expect(page.getByRole('heading',{name:/KeraBench/})).toBeVisible();
 await expect(page.locator('#benchCoverageLabel')).toHaveText('20 / 104 scored');
 expect(await page.locator('#benchCoverage').evaluate(el=>({value:el.value,max:el.max}))).toEqual({value:20,max:104});
 await page.getByRole('button',{name:'KeraCreate',exact:true}).click();
 await expect(page.locator('#createBrief')).toBeVisible();
 await expect(page.getByRole('link',{name:'Open media workspace →'})).toHaveAttribute('href','/cloud');
 await page.locator('#createBrief').fill('ഓണം');
 await page.getByRole('button',{name:'Prepare in KeraChat'}).click();
 await expect(page.locator('#prompt')).toHaveValue(/ഓണം/);
 await page.setViewportSize({width:390,height:844});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 await page.locator('#drawer').click();
 await expect(page.locator('#sidebar')).toHaveClass('open');
 await page.getByRole('button',{name:'KeraVoice',exact:true}).click();
 await expect(page.getByRole('button',{name:'Start Malayalam dictation'})).toBeVisible();
 await expect(page.getByText('each start requires consent',{exact:false})).toBeVisible();
});
