// La Fifoutheque — collecte Met de candidats, jamais de publication automatique.
// API officielle : https://metmuseum.github.io/ (v1.1 depuis octobre 2026).
import { eligible } from './catalogue.mjs';
const base='https://collectionapi.metmuseum.org/public/collection/';
export async function collect({query='landscape',departmentId,offset=0,limit=20,request=fetch,pause=()=>new Promise(r=>setTimeout(r,500))}={}){
 if(typeof query!=='string'||(departmentId!==undefined&&(!Number.isSafeInteger(departmentId)||departmentId<1)))throw new TypeError('Filtres invalides');
 if(!Number.isInteger(offset)||offset<0||!Number.isInteger(limit)||limit<1||limit>500||offset+limit>10000) throw new RangeError('Pagination invalide');
 const params=['hasImages=true','offset='+offset,'limit='+limit];
 if(query.trim())params.push('q='+encodeURIComponent(query.trim()));
 if(departmentId!==undefined)params.push('departmentId='+departmentId);
 async function json(url){
  const options={redirect:'error'};
  if(typeof AbortSignal!=='undefined'&&typeof AbortSignal.timeout==='function')options.signal=AbortSignal.timeout(20000);
  const r=await request(url,options);
  if(!r.ok)throw Error('Met HTTP '+r.status);
  return r.json();
 }
 const page=await json(base+'v1.1/search?'+params.join('&'));
 if(!Number.isSafeInteger(page?.total)||page.total<0)throw Error('Met : total invalide');
 const ids=page.objectIDs===null&&page.total===0?[]:page.objectIDs;
 if(!Array.isArray(ids)||ids.length>limit||ids.some(id=>!Number.isSafeInteger(id)||id<1)||(!ids.length&&offset<Math.min(page.total,10000)))throw Error('Met : page incohérente');
 const candidates=[],errors=[],seen=new Set();
 let processed=0;
 for(const id of ids){
  if(seen.has(id)){processed++;continue;}
  await pause();
  try{
   const record=await json(base+'v1/objects/'+id);
   if(record?.objectID!==id)throw Error('Met : identifiant divergent');
   if(eligible(record))candidates.push({record,review:null});
   seen.add(id);processed++;
  }catch(e){errors.push({id,message:String(e.message||e)});break;}
 }
 const nextOffset=offset+processed;
 return {candidates,errors,total:page.total,nextOffset,processed,done:!errors.length&&nextOffset>=Math.min(page.total,10000),truncatedBySearchLimit:page.total>10000};
}
