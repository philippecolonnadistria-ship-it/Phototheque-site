// La Fifoutheque — independent publication gate, no network or dependencies.
export function publicationErrors(work) {
  const errors = [];
  if (!work || typeof work !== 'object') return ['missing record'];
  for (const key of ['id','titleFr','titleOriginal','institution','sourceUrl','rightsUrl','imageUrl','previewUrl','credit','verifiedAt']) {
    if (typeof work[key] !== 'string' || !work[key].trim()) errors.push(key);
  }
  for (const key of ['sourceUrl','rightsUrl','imageUrl','previewUrl']) {
    try { if (new URL(work[key]).protocol !== 'https:') errors.push(key); } catch { errors.push(key); }
  }
  if (work.commercialRightsVerified !== true || work.imageVerified !== true) errors.push('verification');
  if (![work.pixelWidth,work.pixelHeight].every(n=>Number.isSafeInteger(n)&&n>0)) errors.push('print dimensions');
  if (work.region && !work.geographicEvidence) errors.push('geographic evidence');
  if (work.category === 'cinema' && !work.originalFormatEvidence) errors.push('original poster format');
  return [...new Set(errors)];
}
export function validateCatalogue(works, minimum=100) {
  const ids=new Set(), sources=new Set(), rejected=[];
  for (const work of works) {
    const errors=publicationErrors(work);
    if (ids.has(work?.id)) errors.push('duplicate id');
    ids.add(work?.id);
    // Canonical institutional record URL, ignoring query and fragment.
    try {
      const url = new URL(work.sourceUrl);
      const key = url.origin + url.pathname.replace(/\/+$/, '');
      if (sources.has(key)) errors.push('duplicate institutional source');
      sources.add(key);
    } catch { /* malformed URL already rejected */ }
    if(errors.length) rejected.push({id:work?.id,errors});
  }
  return {ready:works.length>=minimum && rejected.length===0,count:works.length,rejected};
}
// Explicit evidence flags require independent human or automated source verification;
// this gate does not itself verify rights or fetch images.
