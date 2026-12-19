import {test,expect} from '@playwright/test';
import {KeraLLM} from '../../../sdk/kerallm.mjs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
test('JavaScript and Python clients use real authenticated FastAPI sessions and reject unauthorized access',async()=>{
 const base='http://127.0.0.1:8184',a=new KeraLLM({base,token:'a'.repeat(40)}),b=new KeraLLM({base,token:'b'.repeat(40)});
 expect((await a.health()).status).toBe('ok');
 const s=await a.createSession('SDK Malayalam session');
 expect((await a.sessions()).some(x=>x.id===s.id)).toBe(true);
 expect(await a.messages(s.id)).toEqual([]);
 await expect(b.messages(s.id)).rejects.toThrow('HTTP 404');
 expect(await a.deleteSession(s.id)).toEqual({deleted:true});
 const output=execFileSync('python',['-c',`import httpx
from agents.sdk import KeraLLM
with KeraLLM("http://127.0.0.1:8184",token="a"*40) as a, KeraLLM("http://127.0.0.1:8184",token="b"*40) as b:
    assert a.health()["status"]=="ok"
    s=a.create_session("Python SDK")
    assert a.messages(s["id"])==[]
    try:
        b.messages(s["id"])
    except httpx.HTTPStatusError as e:
        assert e.response.status_code==404
    else:
        raise AssertionError("cross-account access")
    assert a.delete_session(s["id"])["deleted"]
print("Python SDK verified")
`],{cwd:fileURLToPath(new URL('../../..',import.meta.url)),encoding:'utf8'});
 expect(output).toContain('Python SDK verified');
});
test('ecosystem home has working module navigation, measured capability labels and mobile layout',async({page})=>{
 await page.goto('/');
 await expect(page.getByRole('heading',{level:1,name:/KeraLLM/})).toBeVisible();
 await expect(page.getByRole('region',{name:'Browser engine capabilities'})).toContainText('Browser capabilities, not loaded model status.');
 await page.getByRole('searchbox',{name:'Search KeraLLM modules'}).fill('district explorer');
 await expect(page.locator('.eco-module')).toHaveCount(1);
 await expect(page.locator('.eco-module')).toHaveAttribute('href','/studio/index.html#tools');
 await page.setViewportSize({width:390,height:844});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await page.locator('.eco-module').click();
 await expect(page.getByRole('heading',{name:/Explore Kerala/})).toBeVisible();
 await page.goto('/cloud');
 await expect(page.getByRole('heading',{level:1,name:'Chat studio'})).toBeVisible();
});
