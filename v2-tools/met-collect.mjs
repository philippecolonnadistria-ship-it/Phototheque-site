// La Fifoutheque — collecteur Met, sans publication ni dépendance externe.
import {writeFileSync} from 'node:fs';
import {candidates} from './met-candidates.mjs';
const base='https://collectionapi.metmuseum.org/public/collection/';
const pause=()=>new Promise(r=>setTimeout(r,500));
async function get(path){
 await pause();
 const r=await fetch(base+path,{redirect:'error',signal:AbortSignal.timeout(15000)});
 if(!r.ok)throw Error('Met HTTP '+r.status);
 return r.json();
}
const output=process.argv[2];
if(!output)throw Error('Usage: node met-collect.mjs candidates.json');
const records=[], seen=new Set();
let failure=null;
try{
 for(let offset=0;offset<1000;offset+=100){
  const page=await get('v1.1/search?hasImages=true&departmentId=11&limit=100&offset='+offset);
  if(!Array.isArray(page.objectIDs)||!page.objectIDs.length)break;
  for(const id of page.objectIDs){
   if(!Number.isSafeInteger(id)||id<=0||seen.has(id))continue;
   seen.add(id);
   const record=await get('v1/objects/'+id);
   if(record.objectID===id&&candidates([record]).length)records.push(record);
   if(records.length>=100)break;
  }
  if(records.length>=100||offset+100>=page.total)break;
 }
}catch(e){failure=e.message;}
const result=candidates(records);
writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({candidates:result.length,publishable:0,failure}));
if(failure||result.length<100)process.exitCode=1;
