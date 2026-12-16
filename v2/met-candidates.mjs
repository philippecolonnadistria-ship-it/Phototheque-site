// La Fifoutheque — candidats uniquement, jamais publication automatique.
// https://metmuseum.github.io/ — recherche v1.1 depuis octobre 2026.
import { eligible } from './catalogue.mjs';
const base='https://collectionapi.metmuseum.org/public/collection/';
export async function collect({query='landscape',offset=0,limit=20,request=fetch,pause=()=>new Promise(r=>setTimeout(r,500))}={}){
 if(!Number.isInteger(offset)||offset<0||!Number.isInteger(limit)||limit<1||limit>100||offset+limit>10000) throw new RangeError('Pagination invalide');
 const params='q='+encodeURIComponent(query)+'&hasImages=true&offset='+offset+'&limit='+limit;
 async function json(url){const r=await request(url);if(!r.ok)throw Error('Met HTTP '+r.status);return r.json();}
 const page=await json(base+'v1.1/search?'+params);
 const ids=Array.isArray(page.objectIDs)?page.objectIDs:[];
 const candidates=[],errors=[];
 for(const id of new Set(ids)){
  if(!Number.isSafeInteger(id)||id<1)continue;
  await pause();
  try{const record=await json(base+'v1/objects/'+id);if(record.objectID===id&&eligible(record))candidates.push({record,review:null});}
  catch(e){errors.push({id,message:String(e.message)});break;}
 }
 return {candidates,errors,total:page.total,nextOffset:errors.length?offset:offset+ids.length};
}
