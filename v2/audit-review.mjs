// La Fifoutheque — audit non destructif avant promotion du catalogue.
// Exécution : node audit-review.mjs review/aic-100-crosschecked-2026-12-22.json
// Contrôle structurel uniquement ; ne prouve ni droits ni accessibilité réseau.
// Aucun fichier publié, aucun drapeau de vérification modifié.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
function audit(input) {
  const rows=Array.isArray(input)?input:input?.records;
  if(!Array.isArray(rows)) throw new TypeError('Catalogue ou objet records attendu');
  const ids=new Map(), images=new Map();
  const validHttps=x=>typeof x==='string'&&/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}(?::[0-9]+)?(?:[/?#][^\s]*)?$/i.test(x);
  const nonempty=x=>typeof x==='string'&&x.trim().length>0;
  for(const r of rows) {
    if(nonempty(r?.id)) ids.set(r.id,(ids.get(r.id)||0)+1);
    if(nonempty(r?.image_url)) images.set(r.image_url,(images.get(r.image_url)||0)+1);
  }
  const entries=rows.map((r,index)=>{
    const issues=[];
    if(!r||typeof r!=='object') return {index,issues:['invalid_record']};
    if(!nonempty(r.id)||ids.get(r.id)!==1) issues.push('id');
    if(!nonempty(r.title_fr)||r.title_fr_reviewed!==true) issues.push('title_fr');
    if(!nonempty(r.title_original)) issues.push('title_original');
    if(!validHttps(r.source_url)) issues.push('source_url');
    if(r.rights_verified!==true||!validHttps(r.rights_url)) issues.push('rights');
    if(r.image_verified!==true||!validHttps(r.image_url)||images.get(r.image_url)!==1) issues.push('image');
    if(r.dimensions_verified!==true||!nonempty(r.original_dimensions)) issues.push('dimensions');
    if(nonempty(r.geography)&&(r.geography_verified!==true||!nonempty(r.geography_evidence))) issues.push('geography');
    if(/cin[eé]ma/i.test(r.category||'')&&!nonempty(r.original_dimensions)) issues.push('cinema_format');
    return {id:r.id,index,issues};
  });
  const blockers={};
  for(const e of entries) for(const reason of e.issues) blockers[reason]=(blockers[reason]||0)+1;
  return {total:rows.length,distinctIds:ids.size,distinctImages:images.size,eligible:entries.filter(e=>!e.issues.length).length,blockers,entries};
}
export {audit};
if(process.argv[2]==='--self-test'){
const good={"id":"synthetic-1","title_fr":"Titre","title_fr_reviewed":true,"title_original":"Title","source_url":"https://example.org/notice","rights_verified":true,"rights_url":"https://example.org/rights","image_verified":true,"image_url":"https://example.org/image.jpg","dimensions_verified":true,"original_dimensions":"30 × 40 cm"};
assert.equal(audit({records:[good]}).eligible,1);
assert.equal(audit([good,good]).eligible,0);
assert.equal(audit([{...good,rights_verified:false}]).blockers.rights,1);
assert.equal(audit([{...good,image_verified:false}]).blockers.image,1);
assert.equal(audit([{...good,geography:"Corse"}]).blockers.geography,1);
assert.equal(audit([{...good,dimensions_verified:false}]).blockers.dimensions,1);
assert.equal(audit([{...good,title_fr_reviewed:false}]).blockers.title_fr,1);
assert.equal(audit([]).eligible,0);
console.log('8 synthetic tests passed');
}else{
const report=audit(JSON.parse(readFileSync(process.argv[2],'utf8')));
console.log(JSON.stringify(report,null,2));
process.exitCode=report.eligible>=Number(process.argv[3]||100)?0:1;
}
// Résultat constaté 2026-12-22, blob 55d53d356d967c8d135472586aff5d14f7abd6c9 :
// {"total":100,"distinctIds":100,"distinctImages":100,"eligible":0,"blockers":{"title_fr":100,"rights":100,"image":100,"dimensions":98}}
// 8 contrôles synthétiques exécutés sur la fonction dans un moteur JavaScript.
// Vérification IIIF : DNS non résolu depuis environnement local ; pas de validation d'image.
// Documentation : https://api.artic.edu/docs/
