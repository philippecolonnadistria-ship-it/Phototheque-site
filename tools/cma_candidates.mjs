// La Fifoutheque — import CMA hors ligne, candidats uniquement.
// API v5.0 (17 décembre 2026) : https://openaccess-api.clevelandart.org/api/docs
// Exécuter : node tools/cma_candidates.mjs export.json candidats.json [candidats-existants.json]
// Le fichier de sortie doit être nouveau et ne doit jamais être catalogue-validated.json.
import {readFileSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {basename} from 'node:path';
export function importCma(payload, existingIds = []) {
  const rows = Array.isArray(payload) ? payload : Array.isArray(payload?.data) ? payload.data : payload?.data && typeof payload.data === 'object' ? [payload.data] : null;
  if (!rows) throw new Error('Format CMA non reconnu');
  const seen = new Set(existingIds);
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
    if (seen.has(id) || !accession || !title || !web || !master) continue;
    seen.add(id);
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
  return candidates;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [, , input, output, previous] = process.argv;
  if (!input || !output || basename(output) === 'catalogue-validated.json') throw Error('Sortie préparatoire uniquement');
  const existing = previous ? JSON.parse(readFileSync(previous,'utf8')) : [];
  if (!Array.isArray(existing)) throw Error('Liste précédente invalide');
  const candidates = importCma(JSON.parse(readFileSync(input,'utf8')),existing.map(r=>r.id));
  writeFileSync(output,JSON.stringify(candidates,null,2)+'\n',{flag:'wx'});
  console.log(candidates.length+' candidats non publiables');
}
