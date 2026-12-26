import {defineConfig} from '@playwright/test';
// Live inference tests that need a normal (non-ephemeral) browser storage quota.
// Playwright's default context is incognito-like and grants a small Cache API
// quota on memory-constrained runners; a persistent profile grants the real one.
export default defineConfig({testDir:'./tests-persistent',timeout:300000,workers:1,
 use:{baseURL:'http://127.0.0.1:4175',headless:true},
 webServer:{cwd:new URL('..',import.meta.url).pathname,command:'python3 -m http.server 4175 --bind 127.0.0.1 --directory public',url:'http://127.0.0.1:4175/studio/index.html',reuseExistingServer:false,timeout:30000}});
