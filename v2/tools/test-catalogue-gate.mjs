// La Fifoutheque — tests du code exact incorporé à l'interface, sans navigateur.
// node v2/tools/test-catalogue-gate.mjs [index.html]
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {test} from 'node:test';
import assert from 'node:assert/strict';
const html=readFileSync(process.argv[2]||fileURLToPath(new URL('../index.html',import.meta.url)),'utf8');
const start=html.indexOf('function specialCollectionOk('),end=html.indexOf('function represented(',start);
assert.ok(start>=0&&end>start,'Catalogue gate not found');
const {validate,minimum}=new Function(html.slice(start,end)+';return {validate:validatedRecords,minimum:meetsInitialCatalogueMinimum}')();
function runChecks(validate,minimum,check){
const row=i=>({id:String(i),title_fr:"Titre fictif",title_original:"Fixture",artist:"Auteur fictif",institution:"Musée fictif",category:"Peinture",title_fr_reviewed:true,rights_verified:true,image_verified:true,dimensions_verified:true,original_dimensions:"10 × 20 cm",dimensions_source:"https://museum.example/art/"+i,source_url:"https://museum.example/art/"+i,rights_url:"https://museum.example/rights",image_url:"https://museum.example/image/"+i+".jpg",preview_width:800,preview_height:600,image_audit:{bytes:1000,sha256:i.toString(16).padStart(64,"0"),checked_at:"2026-12-26T09:00:00Z"}});
const a=row(1),b=row(2),geo={geography:"Corse — Ajaccio",geography_verified:true,geography_evidence:"Notice explicite",geography_evidence_url:a.source_url};
const cinema={category:"Affiches de cinéma",cinema_poster_verified:true,cinema_poster_evidence_url:a.source_url,dimensions_source:a.source_url};
const cases=[
["two valid", [a,b],2],["null", [null,b],1],["duplicate id",[a,{...b,id:" 1 "}],0],
["duplicate notice",[a,{...b,source_url:a.source_url+"?x=1"}],0],
["duplicate image",[a,{...b,image_url:a.image_url+"#detail"}],0],
["duplicate bytes",[a,{...b,image_audit:a.image_audit}],0],
["no audit",[{...a,image_audit:null}],0],["bad dimensions",[{...a,preview_width:0}],0],
["bad SHA",[{...a,image_audit:{...a.image_audit,sha256:"bad"}}],0],
["bad date",[{...a,image_audit:{...a.image_audit,checked_at:"bad"}}],0],
["empty image",[{...a,image_audit:{...a.image_audit,bytes:0}}],0],
["unsafe source",[{...a,source_url:"https://user:pass@museum.example/art/1"}],0],
["unsafe image",[{...a,image_url:"http://museum.example/image/1.jpg"}],0],
["missing dimensions source",[{...a,dimensions_source:undefined}],0],
["insecure dimensions source",[{...a,dimensions_source:"http://museum.example/art/1"}],0],
["credentials in dimensions source",[{...a,dimensions_source:"https://user:pass@museum.example/art/1"}],0],
["unsafe rights",[{...a,rights_url:"javascript:alert(1)"}],0],
["geography without evidence",[{...a,geography:"Corse"}],0],
["geography missing link",[{...a,...geo,geography_evidence_url:undefined}],0],
["geography unsafe link",[{...a,...geo,geography_evidence_url:"http://museum.example/art/1"}],0],
["geography documented",[{...a,...geo}],1],
["Corse category missing location",[{...a,category:"Corse"}],0],
["Corse category wrong place",[{...a,...geo,category:"Corse",geography:"Paris"}],0],
["Corse category documented",[{...a,...geo,category:"Corse"}],1],
["cinema no poster evidence",[{...a,category:"Affiches de cinéma"}],0],
["cinema no dimensions source",[{...a,...cinema,dimensions_source:undefined}],0],
["cinema unsafe link",[{...a,...cinema,cinema_poster_evidence_url:"https://user:pass@museum.example/art/1"}],0],
["cinema documented",[{...a,...cinema}],1],
["mixed Corse cinema without poster evidence",[{...a,...geo,category:"Corse — Affiches de cinéma"}],0],
["mixed Corse cinema without geography",[{...a,...cinema,category:"Corse — Affiches de cinéma"}],0],
["mixed Corse cinema both documented",[{...a,...geo,...cinema,category:"Corse — Affiches de cinéma"}],1],
["missing artist",[{...a,artist:""}],0],
["missing institution",[{...a,institution:""}],0],
["missing category",[{...a,category:""}],0],
["different proxy assets",[{...a,image_url:"https://museum.example/_next/image?q=75&url=a.jpg"},{...b,image_url:"https://museum.example/_next/image?q=75&url=b.jpg"}],2],
["same proxy asset",[{...a,image_url:"https://museum.example/_next/image?q=75&url=a.jpg"},{...b,image_url:"https://museum.example/_next/image?q=75&url=a.jpg#detail"}],0],
["100 unique",Array.from({length:100},(_,i)=>row(i+1)),100]];
for(const key of ["title_fr_reviewed","rights_verified","image_verified","dimensions_verified"])cases.push(["missing "+key,[{...a,[key]:false}],0]);
for(const [name,rows,n] of cases)check(name,()=>validate(rows).length===n);
check("99 rejected",()=>!minimum(validate(Array.from({length:99},(_,i)=>row(i+1)))));
check("100 accepted",()=>minimum(validate(Array.from({length:100},(_,i)=>row(i+1)))));
}
runChecks(validate,minimum,(name,fn)=>test(name,()=>assert.ok(fn())));
// 2026-12-26 : 34/34 assertions sur fonctions extraites du HTML exact et fixtures synthétiques dans moteur V8. CLI Node et navigateur non exécutés. Aucun catalogue réel promu.

// 2026-12-27 : 40/40 assertions V8 sur fonctions exactes et fixtures de cette suite ; CLI Node et navigateur non exécutés.

// 2026-12-29 : correction de la fixture commune (dimensions_source obligatoire depuis le 28/12),
// ajout de 3 tests de régression du justificatif dimensions. Avant : 7/40 échecs ; après : 43/43 assertions réussies dans V8, avec le code exact extrait de v2/index.html (blob 812bed844956c1c1a5e6e1e92e23e4e76483330e).
// Données exclusivement synthétiques, aucune publication. CLI Node non exécutée. Chromium minimal : expiration (124),
// pas de recette navigateur V2 ni publique. DNS local CMA indisponible et endpoint groupé non accessible via web.
// Politique CC0 institutionnelle consultée : https://www.clevelandart.org/open-access-api ;
// documentation AIC : https://api.artic.edu/docs/. Aucun nouvel audit binaire ni candidat promu, IA suspendue.
