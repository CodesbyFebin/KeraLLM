import {defineConfig} from '@playwright/test';
const web=new URL('..',import.meta.url).pathname, root=new URL('../../..',import.meta.url).pathname;
export default defineConfig({testDir:'.',testMatch:'*.spec.mjs',timeout:180000,workers:1,
 use:{actionTimeout:15000,baseURL:'http://127.0.0.1:4174',headless:true,launchOptions:process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}},
 webServer:[
  {cwd:root,command:'python scripts/lab_browser_gateway.py',url:'http://127.0.0.1:8184/health',reuseExistingServer:false,timeout:30000},
  {cwd:web,command:'pnpm start --port 4174 --hostname 127.0.0.1',url:'http://127.0.0.1:4174/lab',env:{KERALLM_API_URL:'http://127.0.0.1:8184'},reuseExistingServer:false,timeout:30000}
 ]});
