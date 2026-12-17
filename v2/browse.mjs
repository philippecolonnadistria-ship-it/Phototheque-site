// La Fifoutheque — recherche et pagination sans dépendance.
const fold = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('fr');
export function browse(records,{query='',category='',geography='',page=1,pageSize=24}={}){
 if(!Array.isArray(records)||!Number.isSafeInteger(page)||page<1||!Number.isSafeInteger(pageSize)||pageSize<1||pageSize>100)throw new RangeError('Pagination invalide');
 const words=fold(query).trim().split(/\s+/).filter(Boolean);
 const matches=records.filter(r=>{
  if(!r || !/^met-[1-9]\d*$/.test(r.id) || ![r.titleFr,r.titleOriginal].every(v=>typeof v==='string'&&v.trim()) || r.rights!=='CC0 (Met Open Access)' || r.rightsSource!=='https://www.metmuseum.org/policies/terms-and-conditions' || !/^\d{4}-\d{2}-\d{2}$/.test(r.checkedAt||'') || ![r.source,r.image,r.thumbnail].every(v=>typeof v==='string'&&/^https:\/\//.test(v)))return false;
  if(category&&fold(r.category)!==fold(category))return false;
  if(geography&&(!r.geographyEvidence||fold(r.geography)!==fold(geography)))return false;
  const hay=fold([r.titleFr,r.titleOriginal,r.artist,r.category,r.geographyEvidence?r.geography:''].join(' '));
  return words.every(w=>hay.includes(w));
 });
 const pages=Math.ceil(matches.length/pageSize);
 const current=Math.min(page,Math.max(1,pages));
 return {items:matches.slice((current-1)*pageSize,current*pageSize),total:matches.length,pages,page:current};
}
