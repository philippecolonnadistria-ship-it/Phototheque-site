// La Fifoutheque — précontrôle du budget gratuit Cloudflare Pages, 29/12/2026.
// Sources : https://developers.cloudflare.com/pages/platform/limits/
// https://developers.cloudflare.com/pages/functions/routing/
// Requêtes statiques gratuites illimitées ; limite 20 000 fichiers et 25 MiB/fichier.
// Ce contrôle ne configure aucun compte, ne déploie rien et ne valide pas les droits.
// 12/12 assertions synthétiques sur assess() exécutées en V8 le 29/12/2026.
// CLI et navigateur de la boutique non testés. Pas de forfait payant ni de Functions.
// À 20 000 œuvres avec un aperçu local par œuvre + HTML + JSON, le plafond est dépassé.
// Ne jamais activer R2, Workers payants ou une autre ressource facturable automatiquement.
import {readdirSync,lstatSync,readFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
function assess(files){
 const limit=20000, maxBytes=25*1024*1024, errors=[], paths=new Set();
 if(!Array.isArray(files))throw Error('Inventaire de fichiers requis');
 let bytes=0, previews=0;
 for(const f of files){
  if(!f||typeof f.path!=='string'||!Number.isSafeInteger(f.bytes)||f.bytes<1||f.kind!=='file'){errors.push('Entrée absente, vide, lien ou non-fichier');continue;}
  const path=f.path;
  if(paths.has(path))errors.push('Doublon : '+path);
  paths.add(path);
  if(!/^(?:index\.html|catalogue-validated\.json|previews\/[A-Za-z0-9_-][A-Za-z0-9_.-]*-843\.webp)$/.test(path)||path.includes('..'))errors.push('Fichier hors liste statique : '+path);
  if(path.startsWith('previews/'))previews++;
  if(f.bytes>maxBytes)errors.push('Fichier >25 MiB : '+path);
  bytes+=f.bytes;
 }
 for(const p of ['index.html','catalogue-validated.json'])if(!paths.has(p))errors.push('Fichier obligatoire absent : '+p);
 if(previews<100)errors.push('Moins de 100 aperçus locaux');
 if(files.length>limit)errors.push('Plafond gratuit dépassé : '+files.length+' / '+limit);
 return {eligible:errors.length===0,files:files.length,previews,bytes,remaining:Math.max(0,limit-files.length),errors,publication:false};
}
export {assess};
function walk(root,rel=''){
 const list=[];
 for(const name of readdirSync(join(root,rel))){
  const path=rel?rel+'/'+name:name, stat=lstatSync(join(root,path));
  if(stat.isDirectory()&&!stat.isSymbolicLink()){
   if(path!=='previews'){list.push({path,kind:'directory',bytes:0});continue;}
   list.push(...walk(root,path));
  }else list.push({path,kind:stat.isFile()?'file':'other',bytes:stat.size});
 }
 return list;
}
if(process.argv[2]){
 const root=resolve(process.argv[2]);if(!lstatSync(root).isDirectory()||lstatSync(root).isSymbolicLink())throw Error('Répertoire de démo réel requis');
 const report=assess(walk(root));
 if(report.eligible){
  try{
   const rows=JSON.parse(readFileSync(join(root,'catalogue-validated.json'),'utf8'));
   const expected=new Set(rows.map(r=>String(r.local_preview||'').replace(/^\.\//,'')));
   const actual=new Set(walk(root).filter(f=>f.path.startsWith('previews/')).map(f=>f.path));
   if(!Array.isArray(rows)||rows.length!==actual.size||expected.size!==actual.size||[...expected].some(p=>!actual.has(p)))throw Error('Correspondance catalogue/aperçus incomplète');
  }catch(e){report.eligible=false;report.errors.push(String(e.message));}
 }
 console.log(JSON.stringify(report,null,2));if(!report.eligible)process.exitCode=1;
}
