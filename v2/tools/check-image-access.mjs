// La Fifoutheque — audit local, sans publication ni modification du catalogue.
// node check-image-access.mjs urls.json > audit.json
import {readFile} from 'node:fs/promises';
const urls=JSON.parse(await readFile(process.argv[2],'utf8'));
if(!Array.isArray(urls)||urls.length>100) throw Error('Lot de 100 URL maximum');
const results=[];
for(const value of new Set(urls)){
 const row={url:value,checkedAt:new Date().toISOString(),accessible:false};
 try{
  const u=new URL(value);
  if(u.origin!=='https://www.artic.edu'||!/^\/iiif\/2\/[a-f0-9-]+\/full\/843,\/0\/default\.jpg$/.test(u.pathname)) throw Error('URL institutionnelle non conforme');
  const r=await fetch(u,{redirect:'error',signal:AbortSignal.timeout(15000)});
  row.status=r.status;
  const bytes=new Uint8Array(await r.arrayBuffer());
  row.bytes=bytes.length;
  row.accessible=r.ok&&/^image\/jpeg/i.test(r.headers.get('content-type')||'')&&bytes[0]===255&&bytes[1]===216&&bytes.at(-2)===255&&bytes.at(-1)===217;
 }catch(e){row.error=String(e);}
 results.push(row);
 await new Promise(resolve=>setTimeout(resolve,1100));
}
console.log(JSON.stringify(results,null,2));
// Ce contrôle ne valide ni les droits ni la résolution d'impression.
// Source : https://api.artic.edu/docs/ (17 décembre 2026).
