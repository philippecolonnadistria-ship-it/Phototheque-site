// La Fifoutheque — extraction hors ligne de manifestes Paris Musées IIIF v2.
// node v2/tools/paris-iiif-review.mjs manifeste.json > nouveau-dossier-revue.json
// node v2/tools/paris-iiif-review.mjs --self-test
// Ne jamais utiliser un fichier du catalogue publié comme sortie.
// Référence réelle observée : https://apicollections.parismusees.paris.fr/iiif/160021211/manifest
// Album à examiner : https://apicollections.parismusees.paris.fr/iiif/160053300/manifest
// Notice album : https://www.parismuseescollections.paris.fr/fr/petit-palais/oeuvres/voyage-d-alexandre-nozal-en-corse
// 72 photographies et une carte selon la notice, 59 visuels annoncés ; ne pas assimiler album, page et photographie.
// Conditions commerciales : https://www.parismuseescollections.paris.fr/fr/les-images-sous-droits
// 2026-12-26 : 9 assertions synthétiques exécutées avec succès sur le moteur JavaScript.
// Pas de test CLI Node, navigateur local/public, téléchargement ou audit SHA. DNS CMA local en échec.
// Aucun déploiement, coût, changement de main/Render ; IA suspendue.
import {readFileSync} from "node:fs";
function extractParisManifest(doc) {
  const clean = v => typeof v === "string" ? v.trim() : "";
  const trusted = v => /^https:\/\/apicollections\.parismusees\.paris\.fr\/[^\s#\\]+$/.test(clean(v));
  const license = "https://creativecommons.org/publicdomain/zero/1.0/";
  const id = clean(doc?.["@id"]);
  if (!/^https:\/\/apicollections\.parismusees\.paris\.fr\/iiif\/\d+\/manifest$/.test(id) || doc["@type"] !== "sc:Manifest" || !Array.isArray(doc.sequences)) throw Error("Manifeste Paris Musées IIIF v2 non reconnu");
  const canvases = doc.sequences.flatMap(s=>Array.isArray(s?.canvases)?s.canvases:[]);
  const keys = new Map(), assets = new Map();
  const results = canvases.map(c=>{
    const cid = clean(c?.["@id"]);
    const copyright = (Array.isArray(c?.metadata)?c.metadata:[]).filter(m=>m?.label==="Copyright").map(m=>clean(m.value));
    const credit = (Array.isArray(c?.metadata)?c.metadata:[]).filter(m=>m?.label==="Droits").map(m=>clean(m.value));
    const images = (Array.isArray(c?.images)?c.images:[]).filter(a=>a?.motivation==="sc:painting" && a?.on===cid);
    const image = images.length===1 ? clean(images[0]?.resource?.["@id"]) : "";
    const asset = image.split("?")[0];
    const validId = cid.startsWith(id+"/canvas/") && trusted(cid);
    if(validId) keys.set(cid,(keys.get(cid)||0)+1);
    if(trusted(image)) assets.set(asset,(assets.get(asset)||0)+1);
    const declared = [c?.width,c?.height].every(n=>Number.isSafeInteger(n)&&n>0);
    const reasons=[];
    if(!validId)reasons.push("Identifiant de canvas non rattaché au manifeste");
    if(copyright.length!==1||copyright[0]!==license||credit.length!==1||!/^CC0\s+Paris Musées\b/i.test(credit[0]))reasons.push("CC0 explicite du canvas absent ou contradictoire");
    if(images.length!==1||!trusted(image)||images[0]?.resource?.format!=="image/jpeg")reasons.push("JPEG institutionnel unique non établi");
    if(!declared)reasons.push("Dimensions du canvas absentes");
    return {canvas_id:cid,canvas_label:clean(c?.label),institutional_image_url:trusted(image)?image:null,declared_canvas_width:declared?c.width:null,declared_canvas_height:declared?c.height:null,credit:credit.length===1?credit[0]:null,rights_url:copyright.length===1?copyright[0]:null,reasons,asset};
  });
  for(const r of results){
    if((keys.get(r.canvas_id)||0)>1)r.reasons.push("Canvas dupliqué");
    if((assets.get(r.asset)||0)>1)r.reasons.push("Fichier partagé entre plusieurs canvases : examiner");
    delete r.asset;
    r.documentary_image_candidate=r.reasons.length===0;
    r.rights_verified=false;r.image_verified=false;r.dimensions_verified=false;r.geography_verified=false;
  }
  return {project:"La Fifoutheque",status:"review-only",manifest_url:id,title_source:clean(doc.label),canvas_count:canvases.length,documentary_image_candidates:results.filter(r=>r.documentary_image_candidate).length,records:results,notes:"Un canvas n'est pas nécessairement une œuvre distincte. Dimensions du support, sujet, droits et octets décodés à valider séparément. Ne pas intégrer au catalogue."};
}
function selfTest(){
 const id="https://apicollections.parismusees.paris.fr/iiif/999/manifest";
 const canvas=(n=1)=>({"@id":id+"/canvas/"+n,width:3000,height:2000,metadata:[{label:"Copyright",value:"https://creativecommons.org/publicdomain/zero/1.0/"},{label:"Droits",value:"CC0 Paris Musées / musée test"}],images:[{motivation:"sc:painting",on:id+"/canvas/"+n,resource:{"@id":"https://apicollections.parismusees.paris.fr/image"+n+".jpg",format:"image/jpeg"}}]});
 const doc=(...canvases)=>({"@id":id,"@type":"sc:Manifest",label:"Fixture",sequences:[{canvases}]});
 const test=(ok,msg)=>{if(!ok)throw Error(msg)};
 let a=extractParisManifest(doc(canvas()));test(a.documentary_image_candidates===1&&!a.records[0].image_verified&&!a.records[0].rights_verified,"valid documentary only");
 let c=canvas();c.metadata=[];test(extractParisManifest({...doc(c),license:"https://creativecommons.org/publicdomain/zero/1.0/"}).documentary_image_candidates===0,"no inheritance");
 c=canvas();c.metadata.push({label:"Copyright",value:"https://example.org/restricted"});test(extractParisManifest(doc(c)).documentary_image_candidates===0,"conflict");
 test(extractParisManifest(doc(canvas(),canvas())).documentary_image_candidates===0,"duplicate canvas");
 c=canvas(2);c.images[0].resource["@id"]=canvas().images[0].resource["@id"]+"?token=2";test(extractParisManifest(doc(canvas(),c)).documentary_image_candidates===0,"duplicate asset");
 c=canvas();c.images[0].on=id+"/canvas/other";test(extractParisManifest(doc(c)).documentary_image_candidates===0,"wrong target");
 c=canvas();c.width=0;test(extractParisManifest(doc(c)).documentary_image_candidates===0,"invalid dimensions");
 c=canvas();c.images[0].resource["@id"]="https://example.org/a.jpg";test(extractParisManifest(doc(c)).documentary_image_candidates===0,"external asset");
 test(extractParisManifest(doc(canvas(),canvas(2))).documentary_image_candidates===2,"distinct canvases");
 return 9;
}
export {extractParisManifest,selfTest};
const arg=process.argv[2];
if(arg==="--self-test") console.log(selfTest()+" tests réussis");
else if(arg) console.log(JSON.stringify(extractParisManifest(JSON.parse(readFileSync(arg,"utf8"))),null,2));
