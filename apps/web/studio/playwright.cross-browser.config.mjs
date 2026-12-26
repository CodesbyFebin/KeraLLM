import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests-cross-browser',timeout:60000,workers:1,
 projects:['chromium','firefox','webkit'].map(browserName=>({name:browserName,use:{browserName,baseURL:'http://127.0.0.1:4176',headless:true,...(browserName==='chromium'&&process.env.CHROMIUM_PATH?{launchOptions:{executablePath:process.env.CHROMIUM_PATH}}:{})}})),
 webServer:{cwd:new URL('..',import.meta.url).pathname,command:'python3 -m http.server 4176 --bind 127.0.0.1 --directory public',url:'http://127.0.0.1:4176/studio/index.html',reuseExistingServer:false,timeout:30000}});
