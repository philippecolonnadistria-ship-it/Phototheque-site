// La Fifoutheque — catalogue indépendant
export function eligible(record) {
 return !!record && record.isPublicDomain === true &&
 Number.isSafeInteger(record.objectID) && record.objectID > 0 &&
 typeof record.title === 'string' && !!record.title.trim() &&
 [record.primaryImage,record.primaryImageSmall,record.objectURL].every(v => typeof v === 'string' && /^https:\/\//.test(v));
}
export function normalize(record, review) {
 if (!eligible(record) || !review || typeof review.titleFr !== 'string' || !review.titleFr.trim() ||
 review.imageVerified !== true || review.rightsReviewed !== true ||
 !/^\d{4}-\d{2}-\d{2}$/.test(review.checkedAt || '')) return null;
 return {id:'met-'+record.objectID,titleFr:review.titleFr.trim(),titleOriginal:record.title,
 artist:record.artistDisplayName || '',source:record.objectURL,image:record.primaryImage,
 thumbnail:record.primaryImageSmall,rights:'CC0 (Met Open Access)',rightsSource:'https://www.metmuseum.org/policies/terms-and-conditions',
 checkedAt:review.checkedAt,category:review.category || 'Art',dimensionsOriginal:record.dimensions || '',
 geography:review.geographyEvidence ? (review.geography || '') : '',geographyEvidence:review.geographyEvidence || ''};
}
