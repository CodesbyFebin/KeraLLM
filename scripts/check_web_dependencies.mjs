// Gate new vendored trees and direct dependency licenses. Transitive and
// optional model/data licenses still require separate review.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root=fileURLToPath(new URL('../',import.meta.url));
const entries=execFileSync('git',['ls-files','--stage','-z'],{cwd:root,encoding:'utf8'}).split('\0').filter(Boolean);
for(const line of entries){
 const [meta,name]=line.split('\t');
 assert(!meta.startsWith('160000 '),'Unreviewed git submodule: '+name);
 assert(!/(^|\/)deps\//.test(name),'Unreviewed vendored dependency: '+name);
}
const web=path.join(root,'apps/web');
const manifest=JSON.parse(readFileSync(path.join(web,'package.json'),'utf8'));
const allowed=new Set(['Apache-2.0','MIT','BSD-2-Clause','BSD-3-Clause','ISC','MPL-2.0','OFL-1.1']);
for(const [name,version] of Object.entries({...manifest.dependencies,...manifest.devDependencies})){
 assert.match(version,/^\d+\.\d+\.\d+(?:[-+][\w.]+)?$/,'Pin '+name);
 const installed=JSON.parse(readFileSync(path.join(web,'node_modules',name,'package.json'),'utf8'));
 assert.equal(installed.version,version,'Installed version differs: '+name);
 assert(allowed.has(installed.license),'Unreviewed/missing license '+name+': '+installed.license);
 console.log(name,version,installed.license);
}
console.log('Direct web dependency and vendored-tree checks passed; not a legal review of transitive dependencies.');
