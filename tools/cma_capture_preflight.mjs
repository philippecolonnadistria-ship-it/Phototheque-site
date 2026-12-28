// La Fifoutheque — contrôle préalable de captures JSON CMA, hors réseau.
// La version 5 est annoncée depuis le 17/12/2026 : https://openaccess-api.clevelandart.org/
// Schéma réel v5 non contrôlé le 28/12/2026 (DNS local et requête web bloqués).
// Ce contrôle utilise le schéma documenté v4 et refuse les données non conformes ; il ne valide pas les images.
// Usage : node tools/cma_capture_preflight.mjs capture.json > /tmp/cma-review.json
// Ne jamais utiliser la sortie comme catalogue-validated.json.
import {readFileSync} from "node:fs";
export function preflight(payload) {
 const clean=v=>typeof v==="string"?v.trim():"";
 const secure=v=>/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}(?:\/[^\s\\]*)?$/i.test(v)&&!/[#]/.test(v);
 const notice=v=>secure(v)&&/^https:\/\/(?:www\.)?clevelandart\.org\/art\/[^/?#]+\/?$/i.test(v);
 if(!payload||!Array.isArray(payload.data))throw Error("Schéma CMA inconnu : champ data absent ou non tableau.");
 const candidates=[],rejected=[],ids=new Set(),urls=new Set();
 for(const r of payload.data){
  const id=typeof r?.id==="number"&&Number.isSafeInteger(r.id)&&r.id>0?String(r.id):clean(r?.id);
  const accession=clean(r?.accession_number),title=clean(r?.title),source=clean(r?.url),image=clean(r?.images?.web?.url);
  const reason=!r||typeof r!=="object"?"notice invalide":r.share_license_status!=="CC0"?"droits image non explicitement CC0":!/^\d+$/.test(id)||!accession||!title?"identité institutionnelle incomplète":!notice(source)?"URL notice institutionnelle inattendue":!secure(image)?"URL aperçu HTTPS absente":ids.has(id)||urls.has(image)?"doublon identifiant ou aperçu":null;
  if(reason){rejected.push({id:id||null,reason});continue;}
  ids.add(id);urls.add(image);
  candidates.push({id:"cma-"+id,accession_number:accession,title_original:clean(r.title_in_original_language)||title,title_source:title,title_fr:"",title_fr_reviewed:false,artist:(Array.isArray(r.creators)?r.creators.map(c=>clean(c?.description)).filter(Boolean).join("; "):""),institution:"Cleveland Museum of Art",source_url:source,image_url:image,rights_declared:"CC0",rights_url:"https://www.clevelandart.org/open-access",rights_verified:false,image_verified:false,original_dimensions:clean(r.measurements),dimensions_source:source,dimensions_verified:false,category:"",geography:"",geography_verified:false,source_culture:Array.isArray(r.culture)?r.culture:[],source_type:clean(r.type)});
 }
 return {source:"Cleveland Museum of Art",api_version:"non confirmée par le fichier",input_count:payload.data.length,accepted_count:candidates.length,rejected_count:rejected.length,validated_count:0,candidates,rejected};
}
if(process.argv[2]){try{console.log(JSON.stringify(preflight(JSON.parse(readFileSync(process.argv[2],"utf8"))),null,2));}catch(e){console.error(e.message);process.exitCode=1;}}
// 28/12/2026 : 10 contrôles de la fonction sur données synthétiques réussis dans un moteur JS.
// CLI Node, accès image réel, intégration et navigateur V2 : non testés durant ce contrôle.
// Chromium lancé localement, navigation de diagnostic refusée (ERR_BLOCKED_BY_ADMINISTRATOR).
// Aucune publication, aucune œuvre validée supplémentaire.
