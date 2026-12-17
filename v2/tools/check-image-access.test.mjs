import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const script=fileURLToPath(new URL('./check-image-access.mjs',import.meta.url));
test('audit rejects invalid origins, deduplicates and never calls network for invalid URLs',async()=>{
 const dir=await mkdtemp(join(tmpdir(),'fifoutheque-'));
 try {
 const input=join(dir,'urls.json');
 const mock=join(dir,'mock.mjs');
 await writeFile(mock,"globalThis.fetch=()=>{throw Error('unexpected network call')};");
 const invalid=['https://example.com/image.jpg','https://www.artic.edu/iiif/2/abc/full/1200,/0/default.jpg'];
 await writeFile(input,JSON.stringify([...invalid,invalid[0]]));
 const run=spawnSync(process.execPath,['--import',mock,script,input],{encoding:'utf8',timeout:10000});
 assert.equal(run.status,0,run.stderr);
 const rows=JSON.parse(run.stdout);
 assert.equal(rows.length,2);
 for(const row of rows){assert.equal(row.accessible,false);assert.match(row.error,/non conforme/);}
 await writeFile(input,JSON.stringify(Array(101).fill(invalid[0])));
 const oversized=spawnSync(process.execPath,[script,input],{encoding:'utf8',timeout:10000});
 assert.notEqual(oversized.status,0);
 assert.match(oversized.stderr,/100 URL maximum/);
 } finally {await rm(dir,{recursive:true,force:true});}
});
test('audit distinguishes HTTP success from valid JPEG markers using mocked responses',async()=>{
 const dir=await mkdtemp(join(tmpdir(),'fifoutheque-'));
 try {
 const input=join(dir,'urls.json'),mock=join(dir,'mock.mjs');
 await writeFile(input,JSON.stringify(['a','b','c'].map(x=>'https://www.artic.edu/iiif/2/'+x+'/full/843,/0/default.jpg')));
 await writeFile(mock,`globalThis.fetch=async u=>{const id=u.pathname.split('/')[3];return new Response(new Uint8Array(id==='b'?[1,2,3]:[255,216,255,217]),{status:id==='c'?404:200,headers:{'content-type':'image/jpeg'}})};`);
 const run=spawnSync(process.execPath,['--import',mock,script,input],{encoding:'utf8',timeout:10000});
 assert.equal(run.status,0,run.stderr);
 assert.deepEqual(JSON.parse(run.stdout).map(r=>r.accessible),[true,false,false]);
 } finally {await rm(dir,{recursive:true,force:true});}
});
