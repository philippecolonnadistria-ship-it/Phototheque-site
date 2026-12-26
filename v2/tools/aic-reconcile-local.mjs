// La Fifoutheque — rapprochement des candidats avec l'export AIC complet, sans réseau.
// Usage: node v2/tools/aic-reconcile-local.mjs revue.json /chemin/json/artworks sortie.json
// Export officiel: https://artic-api-data.s3.amazonaws.com/artic-api-data.tar.bz2
// Documentation de la structure: https://github.com/art-institute-of-chicago/api-data
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
export function enrich(review,records,checkedAt){
  if(!Array.isArray(review?.records)||!Array.isArray(records)||!Number.isFinite(Date.parse(checkedAt)))throw Error("Entrée invalide");
  const byId=new Map(), duplicate=new Set();
  for(const entry of records){const r=entry?.data??entry;if(!Number.isSafeInteger(r?.id))continue;if(byId.has(r.id))duplicate.add(r.id);byId.set(r.id,r);}
  const counts={matched:0,missing:0,conflict:0,dimensions_added:0,public_domain_confirmed:0};
  const rows=review.records.map(old=>{
    const m=/^aic-([1-9]\d*)$/.exec(old.id??"");
    const id=m?Number(m[1]):0,r=byId.get(id);
    if(!r){counts.missing++;return old;}
    const image=/^https:\/\/www\.artic\.edu\/iiif\/2\/([a-f0-9-]{36})\/full\/(?:400|843),\/0\/default\.jpg$/i.exec(old.image_url??"");
    const normalize=s=>String(s??"").normalize("NFC").trim();
    if(duplicate.has(id)||!image||normalize(r.image_id).toLowerCase()!==image[1].toLowerCase()||!normalize(r.title)||normalize(r.title)!==normalize(old.title_original)||!normalize(r.main_reference_number)||normalize(r.main_reference_number)!==normalize(old.accession)){
      counts.conflict++;return {...old,offline_metadata_evidence:{checked_at:checkedAt,status:'identity-conflict'},institutional_public_domain_verified:false,rights_verified:false,image_verified:false,dimensions_verified:false};
    }
    counts.matched++;
    const source="https://api.artic.edu/api/v1/artworks/"+id;
    const updated={...old,offline_metadata_evidence:{source,checked_at:checkedAt,source_updated_at:r.source_updated_at??null,accession:r.main_reference_number,image_id:r.image_id,public_domain:r.is_public_domain===true,copyright_notice:r.copyright_notice??null,dimensions:r.dimensions??null,method:"Export JSON complet fourni localement ; pas de requête API ni décodage image."}};
    if(r.is_public_domain===true&&!String(r.copyright_notice??'').trim()){
      updated.institutional_public_domain_verified=true;
      counts.public_domain_confirmed++;
    }else{
      // Do not preserve a contradictory approval from an older review.
      updated.institutional_public_domain_verified=false;
      updated.rights_verified=false;
    }
    if(typeof r.dimensions==="string"&&r.dimensions.trim()&&!old.dimensions_verified){
      updated.original_dimensions=r.dimensions.trim();
      updated.dimensions_verified=true;
      updated.dimensions_source=source;
      counts.dimensions_added++;
    }
    return updated;
  });
  return {...review,records:rows,offline_metadata_review:{checked_at:checkedAt,counts,source_dataset:"https://github.com/art-institute-of-chicago/api-data",note:"La concordance des métadonnées ne vaut pas validation des droits de la reproduction ou de l'image. Le lieu de création ne prouve pas le sujet représenté."}};
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 if(process.argv.length!==5)throw Error('Arguments: revue.json dossier-artworks sortie.json');
 const review=JSON.parse(readFileSync(process.argv[2],'utf8'));
 if(!Array.isArray(review.records))throw Error('Tableau records attendu');
 const ids=new Set(review.records.map(r=>/^aic-([1-9]\d*)$/.exec(r.id??'')?.[1]).filter(Boolean));
 const records=[];
 for(const id of ids){try{records.push(JSON.parse(readFileSync(join(process.argv[3],id+'.json'),'utf8')))}catch(e){if(e.code!=='ENOENT')throw e;}}
 const result=enrich(review,records,new Date().toISOString());
 writeFileSync(process.argv[4],JSON.stringify(result,null,2)+'\n',{flag:'wx',encoding:'utf8'});
 console.log(JSON.stringify(result.offline_metadata_review.counts));
}
// 2026-12-26 : 12 assertions synthétiques sur la fonction enrich dans un moteur JS.
// CLI Node non exécutée. Le dépôt institutionnel confirme que seuls dix exemples par endpoint
// sont présents sur GitHub; l'archive complète est externe. DNS local CMA indisponible;
// AIC API et politique image inaccessibles via les ouvertures web. Aucun audit image réel.
// Chromium headless : timeout de 8 s sur page minimale data:, aucun test V2 ni public.
// Aucun candidat promu ni déploiement. IA suspendue.

// 2026-12-26 03:10 CET : correction du filtre CLI (identifiants numériques) et du
// saut de ligne JSON ; invalidation des approbations anciennes en cas de conflit
// d'identité ou de notice de copyright contraire. 14 assertions JS synthétiques
// réussies (fonction, expression CLI, fin de ligne) ; CLI Node complète non exécutée.
// DNS AIC/CMA toujours indisponible ; Chromium data: minimal interrompu après 12 s.
// Documentation vérifiée : https://api.artic.edu/docs/ ; https://www.clevelandart.org/open-access
// Aucun nouveau droit/image validé, aucun test navigateur V2/public, aucune publication.
