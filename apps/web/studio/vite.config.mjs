import {defineConfig} from 'vite';import {fileURLToPath} from 'node:url';import {resolve} from 'node:path';
const root=fileURLToPath(new URL('.',import.meta.url));
export default defineConfig({root,base:'/studio/',build:{outDir:resolve(root,'../public/studio'),emptyOutDir:true,assetsInlineLimit:(file)=>/\.woff2?$/.test(file)?true:undefined,target:'es2022'},server:{host:'127.0.0.1'}});
