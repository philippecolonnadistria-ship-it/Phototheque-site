// La Fifoutheque — conversion hors ligne, aucune publication automatique.
// Source: https://api.artic.edu/docs/ (consultée le 21 décembre 2026).
// Export requis: id,title,image_id,is_public_domain,artist_title,date_display,place_of_origin.
// Les titres et droits restent explicitement à vérifier. Ne jamais servir ce fichier dans v2/.
// Usage: node tools/aic_candidates.mjs export-musee.json candidats-a-verifier.json
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export function candidates(payload) {
  const rows = Array.isArray(payload) ? payload : payload?.data;
  if (!Array.isArray(rows)) throw new Error("Export institutionnel invalide");
  const seenIds = new Set(), seenImages = new Set(), out = [];
  for (const r of rows) {
    if (!r || r.is_public_domain !== true || !Number.isSafeInteger(r.id) || r.id <= 0 ||
        typeof r.title !== "string" || !r.title.trim() ||
        typeof r.image_id !== "string" || !/^[a-f0-9-]{36}$/i.test(r.image_id)) continue;
    if (seenIds.has(r.id) || seenImages.has(r.image_id.toLowerCase())) continue;
    seenIds.add(r.id); seenImages.add(r.image_id.toLowerCase());
    const place = typeof r.place_of_origin === "string" ? r.place_of_origin.trim() : "";
    out.push({
      id: "aic-" + r.id,
      institution: "Art Institute of Chicago",
      museum_title: r.title.trim(),
      title_original: null,
      title_fr: null,
      artist: r.artist_title || null,
      date: r.date_display || null,
      source_url: "https://api.artic.edu/api/v1/artworks/" + r.id,
      notice_url: "https://www.artic.edu/artworks/" + r.id,
      rights_url: "https://www.artic.edu/image-licensing",
      source_public_domain: true,
      rights_reviewed: false,
      image_verified: false,
      image_url: "https://www.artic.edu/iiif/2/" + r.image_id + "/full/843,/0/default.jpg",
      image_file: "aic-" + r.id + ".jpg",
      origin_reported: place || null,
      geography_evidence: place ? "Lieu d'origine indiqué par le musée : " + place + " (ne prouve pas le sujet représenté)." : null,
      geography_subject: null,
      category: null,
      editorial_status: "à vérifier"
    });
  }
  return out;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (process.argv.length !== 4) throw Error('Usage: node tools/aic_candidates.mjs export.json candidats.json');
  const input = JSON.parse(readFileSync(process.argv[2], 'utf8'));
  const output = candidates(input);
  if (!output.length) throw Error('Aucun candidat : fichier non créé');
  // Refuse d'écraser une revue éditoriale existante.
  writeFileSync(process.argv[3], JSON.stringify(output, null, 2) + '\n', {flag:'wx'});
  console.log(output.length + ' candidats non validés ; aucune publication.');
}
