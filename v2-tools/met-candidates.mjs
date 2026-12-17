// La Fifoutheque — independent offline candidate adapter.
// Sources checked 2026-12-17:
// https://metmuseum.github.io/
// https://www.metmuseum.org/policies/image-resources
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const image = s => {try {const u=new URL(s);return u.protocol==='https:' && u.hostname==='images.metmuseum.org' && !u.username && !u.password;}catch{return false;}};
export function candidates(records) {
 const seen=new Set(), out=[];
 for(const r of records) {
  if(!r || r.isPublicDomain!==true || !Number.isSafeInteger(r.objectID) || r.objectID<=0 || seen.has(r.objectID) || !image(r.primaryImage) || !image(r.primaryImageSmall) || typeof r.title!=='string' || !r.title.trim()) continue;
  seen.add(r.objectID);
  out.push({id:'met-'+r.objectID, titleOriginal:r.title.trim(), titleFr:null, artist:r.artistDisplayName||null, originalDimensions:r.dimensions||null, creationGeography:{country:r.country||null,region:r.region||null,city:r.city||null}, depictedGeography:null, source:'The Metropolitan Museum of Art', sourceUrl:'https://www.metmuseum.org/art/collection/search/'+r.objectID, rights:'CC0 (institutional declaration)', rightsPolicy:'https://www.metmuseum.org/policies/image-resources', previewUrl:r.primaryImageSmall, printUrl:r.primaryImage, credit:r.creditLine||null, validation:{rights:false,image:false,translation:false,geography:false,printResolution:false}, publishable:false});
 }
 return out;
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 if(process.argv[2]==='--self-test'){
 const r={objectID:1,isPublicDomain:true,title:'Test',primaryImage:'https://images.metmuseum.org/a.jpg',primaryImageSmall:'https://images.metmuseum.org/b.jpg',country:'France'};
 const a=candidates([r,r,{...r,objectID:2,isPublicDomain:false},{...r,objectID:3,primaryImage:'https://example.org/a.jpg'}]);
 assert.equal(a.length,1);assert.equal(a[0].publishable,false);assert.equal(a[0].titleFr,null);assert.equal(a[0].depictedGeography,null);assert.equal(a[0].validation.rights,false);console.log('5 assertions passed');
 } else {
 const [, ,input,output]=process.argv;if(!input||!output||input===output)throw Error('Usage: node met-candidates.mjs input.json candidates.json');
 const records=JSON.parse(readFileSync(input,'utf8'));if(!Array.isArray(records))throw Error('Expected array of Met object records');
 writeFileSync(output,JSON.stringify(candidates(records),null,2)+'\n',{flag:'wx'});
 }
}
