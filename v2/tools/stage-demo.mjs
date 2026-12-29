// La Fifoutheque — préparer un répertoire statique minimal pour recette locale.
// Ne publie rien. N'exécute aucun workflow. Node.js, sans dépendance.
// node v2/tools/stage-demo.mjs --self-test
// node v2/tools/stage-demo.mjs /chemin/vers/repertoire-neuf
import {readFileSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
function specialCollectionOk(r){
  const norm=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
  const secure=v=>typeof v==='string'&&!/[\s\\]/.test(v)&&/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}(?:\/[^?#]*)?(?:\?[^#]*)?(?:#.*)?$/i.test(v);
  const category=norm(r.category);
  if(/\b(corse|corsica)\b/.test(category)){
    if(!(r.geography_verified===true&&/\b(corse|corsica)\b/.test(norm(r.geography))&&typeof r.geography_evidence==='string'&&!!r.geography_evidence.trim()&&secure(r.geography_evidence_url)))return false;
  }
  if(/\bcinema\b/.test(category)){
    return r.cinema_poster_verified===true&&secure(r.cinema_poster_evidence_url)&&r.dimensions_verified===true&&secure(r.dimensions_source)&&typeof r.original_dimensions==='string'&&!!r.original_dimensions.trim();
  }
  return true;
}
function prepareCatalogue(rows,minimum=100){
  if(!Array.isArray(rows)||!Number.isSafeInteger(minimum)||minimum<1||rows.length<minimum)throw Error('Palier non atteint');
  const str=x=>typeof x==='string'&&x.trim().length>0;
  const url=v=>typeof v==='string'&&!/[\s\\]/.test(v)&&/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}(?:\/[^?#]*)?(?:\?[^#]*)?(?:#.*)?$/i.test(v);
  const canon=x=>{const m=x.match(/^https:\/\/([a-z0-9.-]+\.[a-z]{2,})(\/[^?#]*)?/i);return m?'https://'+m[1].toLowerCase()+(m[2]||'').replace(/\/+$/,''):'';};
  const imageKey=x=>url(x)?x.split('#')[0]:'';
  const ids=new Set(),sources=new Set(),images=new Set(),hashes=new Set();
  return rows.map(r=>{
    if(!r||!str(r.id)||r.id!==r.id.trim()||!str(r.title_fr)||!str(r.title_original)||!str(r.artist)||!str(r.institution)||!str(r.category)||!str(r.original_dimensions)||!url(r.dimensions_source)||![r.title_fr_reviewed,r.rights_verified,r.dimensions_verified,r.image_verified].every(x=>x===true)||!url(r.image_url)||!url(r.source_url)||!url(r.rights_url||r.rights_source))throw Error('Fiche non validée');
    const a=r.image_audit;
    if(!a||!Number.isSafeInteger(a.bytes)||a.bytes<1||typeof a.sha256!=='string'||!/^[a-f0-9]{64}$/i.test(a.sha256)||!str(a.checked_at)||!Number.isFinite(Date.parse(a.checked_at))||![r.preview_width,r.preview_height].every(x=>Number.isSafeInteger(x)&&x>0))throw Error('Audit image absent ou incomplet');
    if(str(r.geography)&&(r.geography_verified!==true||!str(r.geography_evidence)||!url(r.geography_evidence_url)))throw Error('Lieu non documenté');
    if(!specialCollectionOk(r))throw Error('Collection spéciale sans preuve documentaire');
    for(const [set,key] of [[ids,r.id],[sources,canon(r.source_url)],[images,imageKey(r.image_url)],[hashes,a.sha256.toLowerCase()]]){if(set.has(key))throw Error('Doublon');set.add(key);}
    const fields=['id','title_fr','title_original','artist','institution','accession','accession_number','date','date_display','category','original_dimensions','source_url','rights_url','rights_source','image_url','title_fr_reviewed','rights_verified','dimensions_verified','image_verified','preview_width','preview_height','geography','geography_verified','geography_evidence','geography_evidence_url','cinema_poster_verified','cinema_poster_evidence_url','dimensions_source'];
    // Les métadonnées publiques sont des scalaires. Refuser les structures imbriquées
    // même sous un nom de champ autorisé : elles peuvent contenir des notes privées.
    const booleanFields=new Set(['title_fr_reviewed','rights_verified','dimensions_verified','image_verified','geography_verified','cinema_poster_verified']);
    const numberFields=new Set(['preview_width','preview_height']);
    const out=Object.fromEntries(fields.filter(k=>Object.hasOwn(r,k)&&
      (booleanFields.has(k)?typeof r[k]==='boolean':numberFields.has(k)?Number.isSafeInteger(r[k]):str(r[k]))
    ).map(k=>[k,r[k]]));
    // La langue de la notice et celle de création peuvent différer : conserver
    // les titres documentés et leur note publique sans exporter les notes internes.
    for(const k of ['title_source','title_original_note']){
      if(str(r[k]))out[k]=r[k].trim();
    }
    out.image_audit={bytes:a.bytes,sha256:a.sha256,checked_at:a.checked_at};
    return out;
  });
}
function selfTest(){
 const r={id:'a',title_fr:'Titre',title_original:'Title',artist:'Auteur non identifié',institution:'Musée fictif',category:'Peinture',title_fr_reviewed:true,rights_verified:true,dimensions_verified:true,image_verified:true,original_dimensions:'10 × 20 cm',dimensions_source:'https://museum.example/1',source_url:'https://museum.example/1',rights_url:'https://museum.example/rights',image_url:'https://museum.example/1.jpg',preview_width:843,preview_height:600,image_audit:{bytes:1000,sha256:'a'.repeat(64),checked_at:'2026-12-22T00:00:00Z'},internal_note:'not public'};
 const reject=(rows,n=1)=>{try{prepareCatalogue(rows,n);return false}catch{return true}};
 const cases=[
 ()=>{const fields={accession:'1930.2',date:'1900',geography:'Corse',geography_verified:true,geography_evidence:'Notice fictive',geography_evidence_url:'https://museum.example/evidence'};const out=prepareCatalogue([{...r,...fields}],1)[0];return Object.entries(fields).every(([k,v])=>out[k]===v)},
 ()=>prepareCatalogue([r],1).length===1,
 ()=>!Object.hasOwn(prepareCatalogue([r],1)[0],'internal_note'),
 ()=>reject([r],100),
 ()=>reject([{...r,image_verified:false}]),
 ()=>reject([{...r,rights_verified:false}]),
 ...[null,'','http://museum.example/1','https://museum.example:443/1','https://museum.example/with space'].map(value=>()=>reject([{...r,dimensions_source:value}])),
 ()=>prepareCatalogue([r],1)[0].dimensions_source===r.dimensions_source,
 ()=>reject([{...r,image_audit:null}]),
 ()=>reject([{...r,geography:'Corse'}]),
 ()=>reject([r,{...r,id:'b',source_url:'https://museum.example/2',image_url:'https://museum.example/2.jpg'}],2),
 ()=>reject([r,{...r,id:'b',source_url:'https://museum.example/2',image_url:r.image_url+'#detail',image_audit:{...r.image_audit,sha256:'b'.repeat(64)}}],2),
 ()=>prepareCatalogue([r,{...r,id:'b',source_url:'https://museum.example/2',image_url:r.image_url+'?x=1',image_audit:{...r.image_audit,sha256:'b'.repeat(64)}}],2).length===2,
 ()=>reject([r,{...r,id:'b',source_url:'https://museum.example/2',image_url:r.image_url+'?x=1'}],2),
 ()=>prepareCatalogue(Array.from({length:100},(_,i)=>({...r,id:String(i),source_url:'https://museum.example/'+i,image_url:'https://museum.example/'+i+'.jpg',image_audit:{...r.image_audit,sha256:i.toString(16).padStart(64,'0')}}))).length===100
 ];
 const cinema={...r,category:'Affiches de cinéma',cinema_poster_verified:true,cinema_poster_evidence_url:'https://museum.example/poster',dimensions_source:'https://museum.example/dimensions'};
 const corse={...r,category:'Corse',geography:'Corse — Ajaccio',geography_verified:true,geography_evidence:'Notice fictive',geography_evidence_url:'https://museum.example/location'};
 cases.push(
 ()=>{const out=prepareCatalogue([cinema],1)[0];return out.cinema_poster_verified===true&&out.cinema_poster_evidence_url===cinema.cinema_poster_evidence_url&&out.dimensions_source===cinema.dimensions_source;},
 ()=>reject([{...corse,category:'Affiches cinéma Corse'}]),
 ()=>prepareCatalogue([{...cinema,...corse,category:'Affiches cinéma Corse',cinema_poster_verified:true,cinema_poster_evidence_url:cinema.cinema_poster_evidence_url,dimensions_source:cinema.dimensions_source}],1).length===1,
 ()=>reject([{...cinema,cinema_poster_verified:false}]),
 ()=>reject([{...cinema,dimensions_source:null}]),
 ()=>reject([{...cinema,cinema_poster_evidence_url:'http://museum.example/poster'}]),
 ()=>prepareCatalogue([corse],1)[0].geography_evidence_url===corse.geography_evidence_url,
 ()=>reject([{...corse,geography:'France — Paris'}]),
 ()=>reject([{...corse,geography_evidence_url:null}]),
 ()=>reject([{...r,geography:'Normandie',geography_verified:true,geography_evidence:'Notice fictive',geography_evidence_url:null}]),
 ()=>reject([{...r,geography:'Normandie',geography_verified:true,geography_evidence:'Notice fictive',geography_evidence_url:'http://museum.example/notice'}]),
 ()=>prepareCatalogue([{...r,geography:'Normandie',geography_verified:true,geography_evidence:'Notice fictive',geography_evidence_url:'https://museum.example/notice'}],1).length===1,
 ()=>reject([r,{...r,id:'b',source_url:'https://MUSEUM.example/1/?ref=x',image_url:'https://museum.example/2.jpg',image_audit:{...r.image_audit,sha256:'b'.repeat(64)}}],2),
 ()=>reject([{...cinema,dimensions_source:'https://museum.example:443/dimensions'}]),
 ()=>reject([{...r,source_url:'https://museum.example/with space'}])
 );
 cases.push(...['artist','institution','category'].flatMap(field=>[undefined,'','  ',42].map(value=>()=>reject([{...r,[field]:value}]))));
 cases.push(
 ()=>{const out=prepareCatalogue([{...r,title_original:'猿橋',title_source:'The Monkey Bridge',title_original_note:'Titre japonais transcrit dans la notice.',internal_note:'privé'}],1)[0];return out.title_original==='猿橋'&&out.title_source==='The Monkey Bridge'&&out.title_original_note==='Titre japonais transcrit dans la notice.'&&!Object.hasOwn(out,'internal_note');},
 ()=>{const out=prepareCatalogue([{...r,title_source:'  ',title_original_note:{private:'ne pas diffuser'}}],1)[0];return !Object.hasOwn(out,'title_source')&&!Object.hasOwn(out,'title_original_note');},
 ()=>{const out=prepareCatalogue([{...r,title_source:'  Title  ',title_original_note:'  Titre anglais de la notice.  '}],1)[0];return out.title_source==='Title'&&out.title_original_note==='Titre anglais de la notice.';}
 );
 cases.push(
 ()=>{const out=prepareCatalogue([{...r,accession:{secret:'private'},date:['private'],geography:42,geography_evidence_url:{private:'x'},cinema_poster_verified:'true'}],1)[0];return ['accession','date','geography','geography_evidence_url','cinema_poster_verified'].every(k=>!Object.hasOwn(out,k));},
 ()=>{const out=prepareCatalogue([{...r,accession:'1930.2',date:'1900',geography_verified:false,image_audit:{...r.image_audit,private_note:'x'}}],1)[0];return out.accession==='1930.2'&&out.date==='1900'&&out.geography_verified===false&&out.preview_width===843&&!Object.hasOwn(out.image_audit,'private_note');}
 );
 cases.forEach((f,i)=>{if(!f())throw Error('FAIL '+(i+1))});return cases.length;
}
export {prepareCatalogue};
if(process.argv[2]==='--self-test'){console.log(selfTest()+' tests synthétiques réussis');}
else if(process.argv.length===3){
 const base=resolve(dirname(fileURLToPath(import.meta.url)),'..');
 const out=resolve(process.argv[2]);
 if(out===base||out.startsWith(base+'/'))throw Error('Choisir un nouveau répertoire hors de v2');
 const html=readFileSync(join(base,'index.html'),'utf8');
 if(!html.includes('<title>La Fifoutheque</title>')||!html.includes('noindex,nofollow'))throw Error('Identité ou marquage démo absent');
 const rows=prepareCatalogue(JSON.parse(readFileSync(join(base,'catalogue-validated.json'),'utf8')));
 // mkdir sans recursive : refuse tout chemin existant, même vide.
 mkdirSync(out);
 try{
  writeFileSync(join(out,'index.html'),html,{flag:'wx'});
  writeFileSync(join(out,'catalogue-validated.json'),JSON.stringify(rows)+'\n',{flag:'wx'});
 }catch(e){rmSync(out,{recursive:true,force:true});throw e;}
 console.log(rows.length+' œuvres préparées dans deux fichiers. Aucun déploiement.');
}else{console.error('Usage : stage-demo.mjs REPERTOIRE_NEUF | --self-test');process.exitCode=2;}
// Journal 2026-12-23 : 10 tests synthétiques des fonctions exactes en moteur JS.
// Exécution CLI Node et recette navigateur non réalisées. Catalogue validé absent.
// DNS local AIC/CMA/GitHub indisponible, accès web aux endpoints d'œuvres refusé.
// Politique CMA consultée : https://www.clevelandart.org/open-access
// Documentation API CMA v4 désormais archivée, v5 à vérifier : https://openaccess-api.clevelandart.org/
// Ce paquet exclut review/, tools/, anciens pipelines et données internes. Il ne rend pas les images distantes accessibles et ne constitue pas une autorisation de publier.

// 2026-12-24 : préserve inventaire, date et URL de preuve géographique lors de la préparation. 13/13 tests synthétiques du code exact dans moteur JS, hors CLI et navigateur. Politique CC0 CMA confirmée sur https://www.clevelandart.org/open-access ; tentative locale API CMA : échec DNS. Aucun catalogue réel promu ni déploiement. Render vérifié : service historique sur main, prévisualisations désactivées.

// 2026-12-26 : corrige la perte des preuves cinéma lors de la préparation statique.
// La préparation applique désormais les conditions Corse/cinéma de l'interface et conserve les trois champs nécessaires.
// 20 tests synthétiques sur les fonctions exactes (moteur JS, URL simulée pour les fixtures), plus comparaison avec la porte navigateur sur 100 fiches synthétiques : 100/100 acceptées après préparation. Aucune fixture enregistrée au catalogue.
// CLI Node non exécutée ; Chromium minimal local expiré (124), aucun test navigateur V2 ou public.
// Politique CMA CC0 et API v5 reconsultées : https://www.clevelandart.org/open-access et https://openaccess-api.clevelandart.org/api/docs ; API groupée non accessible via web, DNS local en échec.
// Aucun catalogue réel promu, aucun déploiement, aucune dépense, IA suspendue.

// 2026-12-26 19h10 : alignement du contrôle de provenance du paquet avec le navigateur.
// Lien HTTPS obligatoire pour tout lieu représenté, pas seulement la Corse ;
// normalisation du nom d'hôte des notices pour détecter les doublons.
// 26 assertions exécutées sur les fonctions exactes en moteur JavaScript isolé, données fictives.
// Ni CLI Node complète, ni navigateur local/public testés sur cette modification.
// API AIC : DNS local en échec, URL directe inaccessible via web ; documentation https://api.artic.edu/docs/ accessible.
// Catalogue validé absent, aucun déploiement, aucune dépense, IA suspendue.

// 2026-12-27 : le paquet refuse désormais les fiches sans auteur explicite,
// institution ou collection, comme la promotion et validatedRecords dans index.html.
// 38 tests synthétiques du code exact dans moteur JS, plus comparaison inter-portes :
// 100/100 fiches fictives acceptées et 12 cas invalides rejetés des deux côtés.
// Ni CLI Node complète, ni navigateur V2/public exécutés. Chromium minimal : timeout 10 s.
// DNS local AIC/CMA en échec ; documentation CMA (v4 archivée, v5 depuis le 17/12) :
// https://openaccess-api.clevelandart.org/ ; source AIC : https://github.com/art-institute-of-chicago/api-data.
// Aucun nouvel actif décodé, aucun catalogue promu, aucune publication ou dépense. IA suspendue.

// 2026-12-27 16h10 : conditions Corse et cinéma cumulatives, alignées sur index.html.
// 40 tests synthétiques du code exact exécutés en V8, dont deux cas combinés supplémentaires.
// Chromium Playwright : page mémoire minimale réussie ; navigation HTTP locale minimale bloquée ERR_BLOCKED_BY_ADMINISTRATOR. Pas de recette V2 ni publique.
// API AIC : DNS local curl 6 ; quatre notices et URL IIIF inaccessibles via web. Documentation https://api.artic.edu/docs/ accessible.
// Aucune image réelle validée, aucun catalogue promu, aucun déploiement. IA suspendue.

// 2026-12-28 09h10 : justificatif HTTPS des dimensions obligatoire pour toute œuvre,
// comme dans index.html. 46/46 assertions synthétiques sur les fonctions exactes en moteur JS ;
// ni CLI Node complète, ni navigateur V2/public exécutés. API CMA groupée inaccessible via web,
// DNS local en échec. Politique CC0 : https://www.clevelandart.org/open-access-api
// Aucun catalogue promu, aucun déploiement, aucune dépense, IA suspendue.

// 2026-12-28 18h10 : préserve la provenance linguistique des titres dans le paquet statique,
// sans exporter les notes internes. 49/49 assertions synthétiques sur les fonctions exactes en V8.
// Aucun test CLI complet ni navigateur V2/public ; Chromium minimal data: expiré (124),
// DNS API CMA en échec. Documentation vérifiée : https://openaccess-api.clevelandart.org/api/docs
// Politique CC0 : https://www.clevelandart.org/open-access. Aucun catalogue réel promu,
// aucun déploiement, aucune dépense. IA suspendue.

// 2026-12-29 : empêcher la diffusion de structures internes imbriquées sous des noms
// de métadonnées autorisés dans le paquet. Seuls les scalaires attendus sont conservés.
// 51/51 tests unitaires synthétiques des fonctions exactes en V8 ; contrôle inter-portes
// 100/100 fiches synthétiques acceptées après projection, et rejet du fichier réel de
// 100 candidats. CLI Node et navigateur V2/public non exécutés. Aucun catalogue promu.
// API CMA groupée inaccessible via web et DNS local en échec ; politique CC0 consultée :
// https://www.clevelandart.org/open-access-api. Aucun déploiement, tarifs fictifs, IA suspendue.
