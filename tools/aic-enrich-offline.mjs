// La Fifoutheque — import hors ligne des notices AIC, sans publication.
// Source institutionnelle : https://github.com/art-institute-of-chicago/api-data
// Archive officielle : https://artic-api-data.s3.amazonaws.com/artic-api-data.tar.bz2
// Décompresser localement l'archive officielle, sans l'ajouter au dépôt.
// Usage : node tools/aic-enrich-offline.mjs review.json /chemin/vers/json/artworks review-enriched.json
// La sortie est un nouveau fichier de revue, jamais catalogue-validated.json.
import {readFileSync,writeFileSync} from 'node:fs';
import {join,basename} from 'node:path';
function enrich(review,dump,checkedAt){
  if(!Array.isArray(review?.records)||!Array.isArray(dump))throw Error("Tableaux de notices requis");
  const byId=new Map(), conflicts=new Set();
  for(const d of dump){const row=d?.data??d;if(!Number.isSafeInteger(row?.id))continue;if(byId.has(row.id))conflicts.add(row.id);else byId.set(row.id,row);}
  let matched=0;const issues=[];
  const records=review.records.map(r=>{
    const id=typeof r.id==="string"&&/^aic-\d+$/.test(r.id)?Number(r.id.slice(4)):null;
    const d=byId.get(id);
    if(!d||conflicts.has(id)){issues.push({id:r.id,reason:conflicts.has(id)?"notice dupliquée":"notice absente"});return r;}
    const imageId=typeof d.image_id==="string"&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(d.image_id)?d.image_id:null;
    const expected=imageId?"https://www.artic.edu/iiif/2/"+imageId+"/full/843,/0/default.jpg":null;
    if(!expected||expected!==r.image_url||typeof d.main_reference_number!=="string"||!d.main_reference_number.trim()||d.main_reference_number!==r.accession){issues.push({id:r.id,reason:"inventaire ou image discordants"});return r;}
    if(d.is_public_domain!==true||d.copyright_notice){issues.push({id:r.id,reason:"domaine public absent ou notice de copyright présente"});return r;}
    const source="https://api.artic.edu/api/v1/artworks/"+id;
    const dimensions=typeof d.dimensions==="string"&&d.dimensions.trim()?d.dimensions.trim():null;
    if(r.dimensions_verified===true&&dimensions&&r.original_dimensions!==dimensions){issues.push({id:r.id,reason:"dimensions déjà validées différentes : revue manuelle"});return r;}
    matched++;
    return {...r,...(dimensions?{original_dimensions:dimensions,dimensions_verified:true,dimensions_source:source}:{}),
      institutional_public_domain_verified:true,offline_dump_evidence:{checked_at:checkedAt,source,dataset:"https://github.com/art-institute-of-chicago/api-data",accession:d.main_reference_number,image_id:imageId,is_public_domain:true,copyright_notice:d.copyright_notice??null,source_updated_at:d.updated_at??null,scope:"Métadonnées d’export institutionnel uniquement ; ni licence individuelle de reproduction ni téléchargement/décodage confirmés."}};
  });
  return {...review,status:"review-only",records,offline_dump_review:{checked_at:checkedAt,matched,issues,rights_promoted:0,images_promoted:0}};
}
if(process.argv.length!==5)throw Error('Arguments : revue.json dossier-json-artworks revue-enrichie.json');
const [reviewPath,folder,out]=process.argv.slice(2);
if(basename(out)==='catalogue-validated.json')throw Error('Sortie de revue uniquement');
const review=JSON.parse(readFileSync(reviewPath,'utf8'));
if(!Array.isArray(review.records))throw Error('Fichier de revue invalide');
const dump=[];for(const r of review.records){if(typeof r.id!=='string'||!/^aic-\\d+$/.test(r.id))continue;try{dump.push(JSON.parse(readFileSync(join(folder,r.id.slice(4)+'.json'),'utf8')))}catch(e){if(e.code!=='ENOENT')throw e}}
const result=enrich(review,dump,new Date().toISOString());
writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result.offline_dump_review,null,2));
// 2026-12-29 : 13 assertions unitaires sur la fonction exacte dans V8, données synthétiques.
// CLI sur archive réelle non exécutée. DNS CMA local curl 6 ; endpoint direct CMA et 3 notices AIC indisponibles via web.
// Chromium minimal local expiré (124), aucun test navigateur V2 ou public.
// Catalogue réel : 100 candidats, 16 dimensions vérifiées, 3 statuts institutionnels domaine public,
// 0 droits de reproduction et 0 images validés. Aucune promotion ni publication.
