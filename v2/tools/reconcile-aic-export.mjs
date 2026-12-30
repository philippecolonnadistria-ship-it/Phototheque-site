// La Fifoutheque — rapprochement hors ligne d'un export AIC détaillé avec les candidats.
// Aucun accès réseau, aucune modification du catalogue ni promotion automatique.
// Utilisation : node v2/tools/reconcile-aic-export.mjs candidats.json dossier-artworks rapport.json
// Le dossier doit contenir les notices institutionnelles individuelles <id>.json extraites
// de l'export officiel https://github.com/art-institute-of-chicago/api-data.
// Le rapport est un dossier de relecture, pas un certificat de droits.
// Ne pas confondre dimensions de l'objet et résolution de la reproduction.
// Source technique : https://api.artic.edu/docs/ (consultée le 30 décembre 2026).
import {readFileSync,writeFileSync} from "node:fs";
import {join} from "node:path";
function prepareReview(rows, source, readRecord) {
  if(!Array.isArray(rows)) throw Error("Fiches attendues");
  const seen=new Set(),results=[];
  for(const r of rows){
    if(!/^aic-[1-9]\d*$/.test(r.id)||seen.has(r.id))throw Error("Identifiant invalide ou dupliqué: "+r.id);
    seen.add(r.id);
    const id=Number(r.id.slice(4));
    let raw;
    try{raw=readRecord(id)}catch(e){results.push({id:r.id,status:"lecture impossible",detail:String(e.message||e)});continue;}
    if(raw===null||raw===undefined){results.push({id:r.id,status:"notice absente"});continue;}
    const d=raw.data??raw;
    if(d.id!==id||d.title!==r.title_original){results.push({id:r.id,status:"identité ou titre divergent"});continue;}
    const expected=r.image_url?.match(/^https:\/\/www\.artic\.edu\/iiif\/2\/([a-f0-9-]{36})\/full\/843,\/0\/default\.jpg$/i)?.[1];
    if(!expected||d.image_id!==expected){results.push({id:r.id,status:"identifiant image divergent"});continue;}
    if(d.is_public_domain!==true||d.copyright_notice!=null&&String(d.copyright_notice).trim()!==""){results.push({id:r.id,status:"domaine public non établi ou mention de droits"});continue;}
    if(typeof d.dimensions!=="string"||!d.dimensions.trim()){results.push({id:r.id,status:"dimensions absentes"});continue;}
    results.push({id:r.id,status:"preuve institutionnelle à relire",evidence:{source,notice:`https://api.artic.edu/api/v1/artworks/${id}`,id,title:d.title,image_id:d.image_id,is_public_domain:true,copyright_notice:d.copyright_notice??null,dimensions:d.dimensions,artist_display:d.artist_display??null,source_updated_at:d.source_updated_at??null},needs_image_decode:true,needs_rights_review:true});
  }
  return {name:"La Fifoutheque",status:"review-only",source,total:rows.length,counts:Object.fromEntries([...new Set(results.map(r=>r.status))].map(s=>[s,results.filter(r=>r.status===s).length])),results};
}
export {prepareReview};
if(process.argv[1]?.endsWith("/reconcile-aic-export.mjs")){
 const [candidates,dir,out]=process.argv.slice(2);
 if(!candidates||!dir||!out){console.error("Arguments : candidats.json dossier-artworks rapport.json");process.exitCode=2;}
 else {
  const input=JSON.parse(readFileSync(candidates,"utf8"));
  const report=prepareReview(Array.isArray(input)?input:input.records,"Export AIC local : "+dir,id=>{
   try{return JSON.parse(readFileSync(join(dir,id+".json"),"utf8"))}catch(e){if(e.code==="ENOENT")return null;throw e}
  });
  writeFileSync(out,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
  console.log(JSON.stringify(report.counts));
 }
}
// 30 décembre 2026 : 12 assertions V8 sur la fonction exacte ci-dessus,
// dont lot réel de 100 candidats (blob a5f0480be1f5ae49221c31425267ae222805bdde) et absence d'export simulée.
// Les 11 autres assertions utilisent une notice de test dérivée du premier candidat.
// Pas de test CLI Node ni navigateur V2 : Chromium minimal expire (124).
// DNS local AIC indisponible ; endpoint API direct et notice via web non accessibles.
// Aucun nouveau droit validé, aucune image décodée, aucun déploiement.
