// La Fifoutheque — import CMA hors ligne, candidats uniquement.
// API v5.0 (17 décembre 2026) : https://openaccess-api.clevelandart.org/api/docs
// Exécuter : node tools/cma_candidates.mjs export.json candidats.json [candidats-existants.json]
// Le fichier de sortie doit être nouveau et ne doit jamais être catalogue-validated.json.
import {readFileSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {basename} from 'node:path';
function uniqueCmaCandidates(rows,existing=[]){
  const key=v=>typeof v==='string'?v.trim():'';
  const asset=v=>{if(typeof v!=='string'||!/^https:\/\/openaccess-cdn\.clevelandart\.org\/[^\s?#\\]+$/i.test(v))return '';return v.replace(/^https:\/\/openaccess-cdn\.clevelandart\.org/i,'https://openaccess-cdn.clevelandart.org')};
  const getKeys=r=>[key(r.id),key(r.accession_number||r.accession),asset(r.image_url),asset(r.master_url)];
  const prior=new Set();
  for(const r of existing){if(typeof r==='string'){if(r.trim())prior.add('id:'+r.trim());continue;}if(!r||typeof r!=='object')continue;const [id,acc,web,master]=getKeys(r);if(id)prior.add('id:'+id);if(id.startsWith('cma-')&&acc)prior.add('acc:'+acc);for(const a of [web,master])if(a)prior.add('asset:'+a);}
  const index=new Map(),groups=new Map();
  for(const r of rows){
    if(!r||typeof r!=='object')continue;
    const [id,acc,web,master]=getKeys(r);
    if(!id||!acc||!web||!master||web===master)continue;
    const identity=JSON.stringify([id,acc,web,master,key(r.title_source_en),key(r.title_original),key(r.artist),key(r.original_dimensions)]);
    if(groups.has(identity))continue;
    const keys=['id:'+id,'acc:'+acc,'asset:'+web,'asset:'+master];
    groups.set(identity,{r,keys});
    for(const k of keys){if(!index.has(k))index.set(k,new Set());index.get(k).add(identity);}
  }
  return [...groups.values()].filter(({keys})=>keys.every(k=>!prior.has(k)&&index.get(k).size===1)).map(x=>x.r);
}
export function importCma(payload, existingIds = []) {
  const rows = Array.isArray(payload) ? payload : Array.isArray(payload?.data) ? payload.data : payload?.data && typeof payload.data === 'object' ? [payload.data] : null;
  if (!rows) throw new Error('Format CMA non reconnu');
  const candidates = [];
  const text = v => typeof v === 'string' ? v.trim() : '';
  const asset = v => typeof v === 'string' && /^https:\/\/openaccess-cdn\.clevelandart\.org\/[^\s?#]+$/i.test(v) ? v : '';
  for (const r of rows) {
    if (!r || r.share_license_status !== 'CC0' || !Number.isSafeInteger(r.id) || r.id <= 0) continue;
    const id = 'cma-' + r.id;
    const accession = text(r.accession_number);
    const title = text(r.title);
    const web = asset(r.images?.web?.url);
    const master = asset(r.images?.print?.url);
    if (!accession || !title || !web || !master) continue;
    const original = text(r.title_in_original_language);
    candidates.push({
      id, accession_number: accession, title_fr: '', title_original: original || title,
      title_original_kind: original ? 'Titre en langue originale de la notice' : 'Titre anglais de la notice ; titre historique non renseigné',
      title_source_en: title, artist: (Array.isArray(r.creators) ? r.creators : []).map(c=>text(c?.description)).filter(Boolean).join(' ; '),
      culture_source: Array.isArray(r.culture) ? r.culture.filter(v=>typeof v==='string').join(' ; ') : text(r.culture),
      creation_date_source: text(r.creation_date), geography: '', geography_evidence: '', geography_verified: false,
      original_dimensions: text(r.measurements), category: '', type_source: text(r.type),
      institution: 'Cleveland Museum of Art', source_url: 'https://www.clevelandart.org/art/'+encodeURIComponent(accession),
      record_api_url: 'https://openaccess-api.clevelandart.org/api/artworks/'+r.id,
      rights_url: 'https://www.clevelandart.org/open-access', rights_policy_url: 'https://www.clevelandart.org/terms-and-conditions',
      institution_share_license_status: 'CC0', institution_public_domain: true, rights_verified: false, image_verified: false,
      image_url: web, thumbnail_url: web, master_url: master, review_status: 'pending',
      review_note: 'Import préparatoire : traduction, droits sous-jacents, classement et décodage des images à contrôler. Ne pas publier.'
    });
  }
  return uniqueCmaCandidates(candidates,existingIds);
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [, , input, output, previous] = process.argv;
  if (!input || !output || basename(output) === 'catalogue-validated.json') throw Error('Sortie préparatoire uniquement');
  const existing = previous ? JSON.parse(readFileSync(previous,'utf8')) : [];
  if (!Array.isArray(existing)) throw Error('Liste précédente invalide');
  const candidates = importCma(JSON.parse(readFileSync(input,'utf8')),existing);
  writeFileSync(output,JSON.stringify(candidates,null,2)+'\n',{flag:'wx'});
  console.log(candidates.length+' candidats non publiables');
}

// 2026-12-24 : 13 assertions unitaires synthétiques sur uniqueCmaCandidates : dédoublonnage par identifiant, inventaire, URL web/print (y compris collisions croisées), conflits de titre, comparaison au lot précédent, rejet URL étrangère. Les conflits dans un même lot sont exclus en totalité. Pas de test d’intégration CLI ni de navigateur réussi ; aucun candidat promu. API CMA v5 documentée, accès JSON direct web indisponible et DNS local en échec. Export GitHub CMA data.csv/data.json sous Git LFS (132/347 Mo environ) : pointeurs seulement, pas les données. Ne pas déclencher de workflow ni récupérer le LFS sans vérifier les conditions de gratuité. Sources : https://openaccess-api.clevelandart.org/api/docs ; https://www.clevelandart.org/open-access-api ; https://github.com/ClevelandMuseumArt/openaccess. Chromium minimal : délai dépassé, pas de test V2. Aucun déploiement, IA suspendue.
