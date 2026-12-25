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
 expect(await a.deleteSession(s.id)).toMatchObject({deleted:true});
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
test('one root-scoped install manifest and offline Studio fallback on mobile and desktop',async({page,context})=>{
 await page.goto('/');
 await expect(page.getByRole('status').filter({hasText:'Offline Studio shell ready'})).toBeVisible({timeout:30000});
 const manifest=await page.evaluate(async()=>await (await fetch('/manifest.json')).json());
 expect(manifest.id).toBe('/');expect(manifest.scope).toBe('/');expect(manifest.start_url).toBe('/');
 const scopes=await page.evaluate(async()=> (await navigator.serviceWorker.getRegistrations()).map(r=>new URL(r.scope).pathname));
 expect(scopes).toEqual(['/']);
 await context.setOffline(true);await page.goto('/');
 await expect(page).toHaveURL(/\/studio\/index.html/);
 await expect(page.getByRole('heading',{name:'നമസ്കാരം!'})).toBeVisible();
 expect(await page.locator('link[rel=manifest]').getAttribute('href')).toBe('/manifest.json');
 await page.setViewportSize({width:390,height:844});await expect(page.locator('#prompt')).toBeVisible();
 await page.goto('/lab');await expect(page.getByRole('heading',{name:'KeraLLM is offline'})).toBeVisible();
 await page.getByRole('link',{name:'Open offline Studio'}).click();await expect(page.locator('#prompt')).toBeVisible();
 const cached=await page.evaluate(async()=>{const names=await caches.keys();const entries=await Promise.all(names.map(async n=>(await (await caches.open(n)).keys()).map(r=>new URL(r.url).pathname)));return entries.flat();});
 expect(cached.some(p=>p.includes('wllama-')&&p.endsWith('.wasm'))).toBe(true);
 expect(cached.some(p=>p.startsWith('/api/'))).toBe(false);
});
test('live hybrid switches from real unavailable gateway to local GGUF without fake response',async({page})=>{
 test.skip(!process.env.KERALLM_GGUF_PATH,'Supply real GGUF model for end-to-end hybrid test');
 await page.goto('/studio/index.html');await page.evaluate(()=>navigator.serviceWorker.ready);
 await page.locator('#settings').click();await page.locator('#gguf').setInputFiles(process.env.KERALLM_GGUF_PATH);
 await page.locator('#cloudConsent').check();await page.locator('#token').fill('a'.repeat(40));
 await page.locator('#close').click();await page.locator('#provider').selectOption('hybrid');
 await page.locator('#prompt').fill('Say hello in one short sentence.');
 const unavailable=page.waitForResponse(r=>r.url().endsWith('/api/chat')&&r.status()===503);
 await page.locator('#send').click();await unavailable;
 await expect(page.locator('#notice')).toContainText('Completed · wllama',{timeout:150000});
 await expect(page.locator('.assistant')).not.toBeEmpty();
});

test('new cloud document and speech paths use real authenticated Next gateway',async({request,page})=>{
 const auth={Authorization:'Bearer '+'a'.repeat(40)};
 const bad=await request.get('/api/cowork/sarvam/document');expect(bad.status()).toBe(401);
 const jobs=await request.get('/api/cowork/sarvam/document',{headers:auth});expect(jobs.status()).toBe(200);expect(await jobs.json()).toEqual([]);
 const unknown=await request.get('/api/cowork/sarvam/document/6b8b8f0a-61fa-4e60-883f-8f85d7cdc730',{headers:auth});expect(unknown.status()).toBe(404);
 await page.goto('/studio/index.html#document');await expect(page.locator('#settings')).toBeEnabled();
 await page.locator('#settings').click();await page.locator('#cloudConsent').check();await page.locator('#token').fill('a'.repeat(40));await page.locator('#close').click();
 await page.locator('#cw-cloud-list').click();await expect(page.locator('#cw-cloud-status')).toContainText('Loaded your gateway-owned jobs');
 await page.evaluate(()=>{location.hash='sarvam';});await page.locator('#sarvamText').fill('മലയാളം');await page.locator('#sarvamSpeak').click();
 await expect(page.locator('#cw-sarvam-status')).toContainText('Sarvam API key is not configured');
});
