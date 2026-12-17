import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
test('offline AIC import keeps only unique eligible candidates and never approves them', () => {
 const dir = mkdtempSync(join(tmpdir(), 'fifoutheque-'));
 try {
 const base = {id: 1, title: 'Fixture', image_id: '2d484387-2509-5e8e-2c43-22f9981972eb', is_public_domain: true, place_of_origin: 'France'};
 const fixtures = [base, {data:base}, {...base,id:2,is_public_domain:false}, {...base,id:3,image_id:null}, {...base,id:4,title:''}];
 fixtures.forEach((v,i)=>writeFileSync(join(dir,i+'.json'),JSON.stringify(v)));
 const script = fileURLToPath(new URL('./aic-candidates.mjs',import.meta.url));
 const result = JSON.parse(execFileSync(process.execPath,[script,dir],{encoding:'utf8'}));
 assert.equal(result.length,1);
 assert.equal(result[0].id,'aic-1');
 assert.equal(result[0].status,'candidate');
 assert.equal(result[0].rightsVerified,false);
 assert.equal(result[0].imageVerified,false);
 assert.equal(result[0].frenchTitle,null);
 assert.equal(result[0].depictedLocation,null);
 assert.match(result[0].imageUrl,/\/full\/843,\/0\/default\.jpg$/);
 } finally { rmSync(dir,{recursive:true,force:true}); }
});
