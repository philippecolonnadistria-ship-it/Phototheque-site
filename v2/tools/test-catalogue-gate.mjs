// La Fifoutheque — local unit tests of the exact catalogue gate embedded in index.html.
// node tools/test-catalogue-gate.mjs [path/index.html]
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {test} from 'node:test';
import assert from 'node:assert/strict';
const html=readFileSync(process.argv[2]||fileURLToPath(new URL('../index.html',import.meta.url)),'utf8');
const start=html.indexOf('function validatedRecords('), end=html.indexOf('\nfunction represented(',start);
assert.ok(start>=0&&end>start,'Catalogue gate not found');
const gate=new Function(html.slice(start,end)+';return validatedRecords;')();
const sample={id:'fixture-1',title_fr:'Titre fictif',title_fr_reviewed:true,title_original:'Fixture',rights_verified:true,image_verified:true,dimensions_verified:true,original_dimensions:'30 × 40 cm',image_url:'https://fixture.invalid/1.jpg',source_url:'https://fixture.invalid/notice',rights_url:'https://fixture.invalid/rights'};
test('valid fixture accepted',()=>assert.deepEqual(gate([sample]),[sample]));
test('missing validation flags rejected',()=>{for(const key of ['title_fr_reviewed','rights_verified','image_verified','dimensions_verified'])assert.equal(gate([{...sample,[key]:false}]).length,0,key)});
test('duplicate ids and images rejected',()=>{assert.equal(gate([sample,{...sample,image_url:'https://fixture.invalid/2.jpg'}]).length,0);assert.equal(gate([sample,{...sample,id:'fixture-2'}]).length,0)});
test('unsafe or missing URLs rejected',()=>{for(const key of ['image_url','source_url','rights_url'])for(const url of ['http://fixture.invalid','javascript:alert(1)','https://user:password@fixture.invalid',''])assert.equal(gate([{...sample,[key]:url}]).length,0,key+' '+url)});
test('geography requires explicit evidence',()=>{assert.equal(gate([{...sample,geography:'Corse'}]).length,0);assert.equal(gate([{...sample,geography:'Corse',geography_verified:true,geography_evidence:'Fixture'}]).length,1)});
test('empty or invalid record rejected',()=>assert.deepEqual(gate([null,{},'fixture']),[]));
// Journal 2026-12-22 : 6/6 PASS, Node 22.16.0, index.html reproduit localement
// avec SHA Git identique au blob 8075d06cb1c9529baf5c7068ad7e9521f9410460.
// Fixtures uniquement, aucune preuve de droits ou d'accès image réelle.
// Chromium 144.0.7559.96 : navigation locale interceptée refusée
// (ERR_BLOCKED_BY_ADMINISTRATOR). Aucun test navigateur terminé ni test public.
// DNS local AIC indisponible ; API directe web également inaccessible.
// Documentation officielle consultée : https://api.artic.edu/docs/
// Lot AIC : 100 candidats, 2 statuts institutionnels domaine public et
// dimensions confirmés, 0 droits/image complètement validés à cette date.
// Pas de publication, IA suspendue.
