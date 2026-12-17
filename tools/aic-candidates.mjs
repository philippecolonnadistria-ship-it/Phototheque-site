// La Fifoutheque — offline institutional metadata importer.
// node tools/aic-candidates.mjs dump-directory > candidates.json
// Candidates are NOT approved catalogue entries.
import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
const root = process.argv[2];
if (!root) throw new Error('Provide extracted artworks directory');
const out = [];
const seen = new Set();
for (const name of (await readdir(root)).sort()) {
  if (!name.endsWith('.json')) continue;
  const raw = JSON.parse(await readFile(join(root,name),'utf8'));
  const a = raw.data ?? raw;
  if (a.is_public_domain !== true || !Number.isSafeInteger(a.id) ||
      typeof a.title !== 'string' || !a.title.trim() ||
      typeof a.image_id !== 'string' || !/^[a-f0-9-]{36}$/i.test(a.image_id) ||
      seen.has(a.id)) continue;
  seen.add(a.id);
  out.push({
    id: 'aic-'+a.id, originalTitle: a.title, frenchTitle: null,
    artist: a.artist_display ?? null, originalDimensions: a.dimensions ?? null,
    origin: a.place_of_origin ?? null, depictedLocation: null,
    source: 'Art Institute of Chicago',
    sourceUrl: 'https://www.artic.edu/artworks/'+a.id,
    metadataUrl: 'https://api.artic.edu/api/v1/artworks/'+a.id,
    imageUrl: 'https://www.artic.edu/iiif/2/'+a.image_id+'/full/843,/0/default.jpg',
    publicDomainClaim: true, rightsVerified: false, imageVerified: false,
    status: 'candidate'
  });
}
process.stdout.write(JSON.stringify(out,null,2)+'\n');
