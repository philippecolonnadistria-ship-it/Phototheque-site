// La Fifoutheque : rapprochement hors ligne des notices du dump officiel AIC.
// Source : https://github.com/art-institute-of-chicago/api-data
// Archive : https://artic-api-data.s3.amazonaws.com/artic-api-data.tar.bz2
// Après extraction locale de l'archive, indiquer le dossier json/artworks.
// Usage : node v2/tools/enrich-aic-offline.mjs candidats.json /chemin/json/artworks sortie.json
// Le module ne télécharge rien, ne valide aucune nouvelle image ni droit commercial.
// Tests : node v2/tools/enrich-aic-offline.mjs --self-test
import {readFileSync,writeFileSync} from "node:fs";
import {join} from "node:path";
function enrichAIC(input, records, stamp) {
  const rows=Array.isArray(input)?input:input?.records;
  if(!Array.isArray(rows)||!rows.every(r=>r&&typeof r==="object"))throw Error("Catalogue invalide");
  const notices=new Map();
  for(const entry of records){
    const o=entry?.data??entry;
    if(!Number.isSafeInteger(o?.id)||o.id<1||notices.has(o.id))throw Error("Notice institutionnelle invalide ou dupliquée");
    notices.set(o.id,o);
  }
  const stats={matched:0,missing:0,mismatch:0,dimensions:0,institutionalPD:0};
  const seen=new Set();
  const out=rows.map(r=>{
    const m=/^aic-([1-9]\d*)$/.exec(r.id);
    if(!m)return {...r};
    if(seen.has(r.id))throw Error("Identifiant catalogue dupliqué");
    seen.add(r.id);
    const o=notices.get(Number(m[1]));
    if(!o){stats.missing++;return {...r};}
    const u=/^https:\/\/www\.artic\.edu\/iiif\/2\/([a-f0-9-]+)\/full\/(?:400|843),\/0\/default\.jpg$/i.exec(r.image_url);
    const source="https://api.artic.edu/api/v1/artworks/"+o.id;
    const evidence={dataset:"https://github.com/art-institute-of-chicago/api-data",source,checked_at:stamp,source_updated_at:o.source_updated_at??null,image_id:o.image_id??null,is_public_domain:o.is_public_domain??null,copyright_notice:o.copyright_notice??null,policy:"https://api.artic.edu/docs/#copyright"};
    if(r.source_url!=="https://www.artic.edu/artworks/"+o.id||!u||u[1]!==o.image_id||r.title_original!==o.title){
      stats.mismatch++;return {...r,archive_review:{...evidence,status:"identity-mismatch"},rights_verified:false,image_verified:false,dimensions_verified:false,institutional_public_domain_verified:false};
    }
    stats.matched++;
    const pd=o.is_public_domain===true&&(o.copyright_notice===null||o.copyright_notice==="");
    const dims=typeof o.dimensions==="string"&&o.dimensions.trim().length>0;
    if(pd)stats.institutionalPD++;
    if(dims)stats.dimensions++;
    return {...r,archive_review:{...evidence,status:"matched"},institutional_rights_evidence:evidence,institutional_public_domain_verified:pd,
      rights_verified:pd&&r.rights_verified===true,
      dimensions_verified:dims,
      ...(dims?{original_dimensions:o.dimensions.trim(),dimensions_source:source}:{})};
  });
  return {catalogue:Array.isArray(input)?out:{...input,records:out},stats};
}
function selfTest(){
 const r={id:"aic-42",source_url:"https://www.artic.edu/artworks/42",title_original:"Title",image_url:"https://www.artic.edu/iiif/2/abcd-1234/full/843,/0/default.jpg",rights_verified:false,image_verified:false};
 const o={id:42,title:"Title",image_id:"abcd-1234",dimensions:"12 × 34 cm",is_public_domain:true,copyright_notice:null};
 const run=(rows,records)=>enrichAIC(rows,records,"2026-12-22T17:10:00Z");
 const cases=[
 ["exact identity",()=>run([r],[o]).stats.matched===1],
 ["dimensions",()=>run([r],[o]).catalogue[0].original_dimensions===o.dimensions],
 ["no image or commercial promotion",()=>{const x=run([r],[o]).catalogue[0];return x.institutional_public_domain_verified&&!x.rights_verified&&!x.image_verified}],
 ["missing",()=>run([r],[]).stats.missing===1],
 ["image conflict",()=>!run([{...r,rights_verified:true,image_verified:true}],[{...o,image_id:"abcd-9999"}]).catalogue[0].image_verified],
 ["rights conflict",()=>!run([{...r,rights_verified:true}],[{...o,copyright_notice:"Restricted"}]).catalogue[0].rights_verified],
 ["title conflict",()=>run([r],[{...o,title:"Changed"}]).stats.mismatch===1],
 ["wrapped",()=>run({records:[r]},[{data:o}]).catalogue.records[0].dimensions_verified],
 ["missing dimensions",()=>!run([r],[{...o,dimensions:null}]).catalogue[0].dimensions_verified],
 ["duplicate notice",()=>{try{run([r],[o,o]);return false}catch{return true}}],
 ["duplicate candidate",()=>{try{run([r,r],[o]);return false}catch{return true}}],
 ["no input mutation",()=>{run([r],[o]);return !("dimensions_verified" in r)}]
 ];
 for(const [name,fn] of cases)if(!fn())throw Error("FAIL "+name);
 return cases.length;
}
export {enrichAIC};
if(process.argv[2]==="--self-test")console.log(selfTest()+" tests synthétiques réussis");
else if(process.argv.length===5){
 const input=JSON.parse(readFileSync(process.argv[2],"utf8"));
 const rows=Array.isArray(input)?input:input.records;
 const records=[];
 for(const r of rows){
   const m=/^aic-([1-9]\d*)$/.exec(r.id);
   if(!m)continue;
   try{records.push(JSON.parse(readFileSync(join(process.argv[3],m[1]+".json"),"utf8")));}
   catch(e){if(e.code!=="ENOENT")throw e;}
 }
 const result=enrichAIC(input,records,new Date().toISOString());
 writeFileSync(process.argv[4],JSON.stringify(result.catalogue,null,2)+"\n",{flag:"wx",encoding:"utf8"});
 console.log(JSON.stringify(result.stats));
}else if(process.argv[1]?.endsWith("/enrich-aic-offline.mjs")){console.error("Arguments : catalogue dossier-json-artworks sortie");process.exitCode=2}
// Journal 22/12/2026 : 12 tests synthétiques exécutés dans un moteur JS ;
// CLI Node et navigateur non testés. Le dump complet n'est pas disponible localement.
// Recherche officielle : https://api.artic.edu/docs/ ; https://github.com/art-institute-of-chicago/api-data
// API individuelle et site institutionnel non accessibles via lecture web ; résolution DNS locale en échec.
// Chromium local : essai de chargement d'une page data: interrompu par délai (15 s).
// Aucun nouveau droit/image validé ; aucune publication.
