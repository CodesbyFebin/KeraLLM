// The KeraLearn lesson data has one source of truth: studio/public/learn/lesson-data.
// The legacy /learn/ page expects the same files under public/learn/data, so copy
// them at build/dev time instead of committing a second copy (78 audio clips).
import {cp, mkdir, rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
const web = fileURLToPath(new URL('../', import.meta.url));
const source = resolve(web, 'studio/public/learn/lesson-data');
const target = resolve(web, 'public/learn/data');
await rm(target, {recursive: true, force: true});
await mkdir(target, {recursive: true});
await cp(source, target, {recursive: true});
console.log('Synced KeraLearn lesson data into public/learn/data');
