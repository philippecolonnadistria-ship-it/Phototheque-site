// La Fifoutheque — promotion locale du catalogue, sans réseau ni déploiement.
// Remplace pour la V2 le merge-reviewed.py historique (schéma incompatible).
// Exécuter avec Node.js : node v2/tools/promote-reviewed.mjs --self-test
// node v2/tools/promote-reviewed.mjs candidats.json audit.json v2/catalogue-validated.json
// Le résultat ne sera écrit que si 100 fiches au moins passent les contrôles.
// L'audit doit provenir du décodage des URL institutionnelles (audit-image-decode.py).
// Les droits, les titres et les dimensions doivent être approuvés indépendamment.
// L'absence de lieu représenté documenté n'empêche pas la promotion.
// Aucun changement d'état de validation dans les fichiers sources.
import {readFileSync,writeFileSync} from 'node:fs';
function rowsOf(input) {
  const rows=Array.isArray(input)?input:input?.records;
  if(!Array.isArray(rows)||rows.some(r=>!r||typeof r!=='object'||Array.isArray(r))) throw Error('Tableau de fiches attendu');
  return rows;
}

function nonempty(x){return typeof x==='string'&&x.trim().length>0;}

function https(x){return typeof x==='string'&&!/[\s\\]/.test(x)&&/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}(?:\/[^?#]*)?(?:\?[^#]*)?(?:#.*)?$/i.test(x);}

function canonical(x){if(!https(x))return '';const m=x.match(/^https:\/\/([a-z0-9.-]+\.[a-z]{2,})(\/[^?#]*)?/i);return m?'https://'+m[1].toLowerCase()+(m[2]||'').replace(/\/+$/,''):'';}

// Les paramètres des URL de proxy institutionnel peuvent identifier l'œuvre elle-même.
// Ne jamais les supprimer pour la déduplication d'image ; les SHA-256 restent obligatoires.
function imageKey(x){return https(x)?x.split('#')[0]:'';}

function stamp(x){return typeof x==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)$/.test(x)&&Number.isFinite(Date.parse(x));}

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
function promote(input,auditInput,minimum=100){
  if(!Number.isSafeInteger(minimum)||minimum<1)throw Error('Seuil invalide');
  const rows=rowsOf(input),audits=rowsOf(auditInput),evidence=new Map(),ids=new Map(),sources=new Map(),images=new Map(),hashes=new Map();
  const inc=(m,k)=>{if(k)m.set(k,(m.get(k)||0)+1);};
  for(const a of audits){
    if(!nonempty(a.id)||!https(a.image_url))throw Error('Audit sans identité ou URL HTTPS');
    const k=JSON.stringify([a.id,a.image_url]);
    if(evidence.has(k))throw Error('Preuve dupliquée: '+a.id);
    evidence.set(k,a);
    if(a.ok===true&&typeof a.sha256==='string')inc(hashes,a.sha256.toLowerCase());
  }
  for(const r of rows){inc(ids,nonempty(r.id)?r.id.trim():'');inc(sources,canonical(r.source_url));inc(images,imageKey(r.image_url));}
  const accepted=[],rejected=[];
  for(const r of rows){
    const why=[];
    if(!nonempty(r.id)||r.id!==r.id.trim()||ids.get(r.id)!==1)why.push('identifiant');
    if(!nonempty(r.title_fr)||r.title_fr_reviewed!==true||!nonempty(r.title_original))why.push('titre');
    // Même exigence que validatedRecords dans index.html : aucune fiche anonyme sans mention explicite.
    if(!nonempty(r.artist)||!nonempty(r.institution)||!nonempty(r.category))why.push('auteur / institution / collection');
    if(!https(r.source_url)||sources.get(canonical(r.source_url))!==1)why.push('notice');
    if(r.rights_verified!==true||!https(r.rights_url||r.rights_source))why.push('droits');
    if(r.dimensions_verified!==true||!nonempty(r.original_dimensions)||!https(r.dimensions_source))why.push('dimensions');
    if(nonempty(r.geography)&&(r.geography_verified!==true||!nonempty(r.geography_evidence)||!https(r.geography_evidence_url)))why.push('géographie');
    if(!specialCollectionOk(r))why.push('collection spécifique non documentée');
    if(!https(r.image_url)||images.get(imageKey(r.image_url))!==1)why.push('URL image');
    const a=evidence.get(JSON.stringify([r.id,r.image_url]));
    if(!a||a.ok!==true||![a.width,a.height,a.bytes].every(n=>Number.isSafeInteger(n)&&n>0)||typeof a.sha256!=='string'||!/^[a-f0-9]{64}$/i.test(a.sha256)||hashes.get(a.sha256.toLowerCase())!==1||!stamp(a.checked_at))why.push('décodage image');
    if(why.length){rejected.push({id:r.id,why});continue;}
    accepted.push({...r,image_verified:true,preview_width:a.width,preview_height:a.height,image_audit:{checked_at:a.checked_at,sha256:a.sha256,bytes:a.bytes}});
  }
  return {ready:accepted.length>=minimum,accepted,rejected};
}

function selfTest(){
  const r={id:'a',title_fr:'Titre',title_fr_reviewed:true,title_original:'Title',artist:'Auteur non identifié',institution:'Musée fictif',category:'Peinture',rights_verified:true,rights_url:'https://museum.example/rights',source_url:'https://museum.example/1',original_dimensions:'10 × 20 cm',dimensions_verified:true,dimensions_source:'https://museum.example/1',image_url:'https://museum.example/1.jpg'};
  const a={id:'a',image_url:r.image_url,ok:true,width:843,height:600,bytes:1000,sha256:'a'.repeat(64),checked_at:'2026-12-22T12:00:00Z'};
  const b={...r,id:'b',source_url:'https://museum.example/2',image_url:'https://museum.example/2.jpg'};
  const ba={...a,id:'b',image_url:b.image_url,sha256:'b'.repeat(64)};
  const cases=[
    ['wrapped inputs and no invented location',()=>promote({records:[r]},{records:[a]},1).accepted.length===1],
    ['initial minimum',()=>!promote([r],[a]).ready],
    ['unverified rights rejected',()=>!promote([{...r,rights_verified:false}],[a],1).ready],
    ['unreviewed French title rejected',()=>!promote([{...r,title_fr_reviewed:false}],[a],1).ready],
    ...([null,'','http://museum.example/1','https://museum.example:443/1','https://museum.example/with space'].map(value=>['dimensions source rejected '+value,()=>!promote([{...r,dimensions_source:value}],[a],1).ready])),
    ['unverified dimensions rejected',()=>!promote([{...r,dimensions_verified:false}],[a],1).ready],
    ['wrong image URL rejected',()=>!promote([r],[{...a,image_url:b.image_url}],1).ready],
    ['missing hash rejected',()=>!promote([r],[{...a,sha256:undefined}],1).ready],
    ['duplicate image bytes rejected',()=>promote([r,b],[a,{...ba,sha256:a.sha256}],1).accepted.length===0],
    ['duplicate source rejected',()=>promote([r,{...b,source_url:r.source_url+'?x=1'}],[a,ba],1).accepted.length===0],
    ['geography requires evidence',()=>!promote([{...r,geography:'Corse'}],[a],1).ready],
    ['distinct images and notices accepted',()=>promote([r,b],[a,ba],2).ready],
    ['100 distinct synthetic entries',()=>{const rows=Array.from({length:100},(_,i)=>({...r,id:String(i),source_url:'https://museum.example/'+i,image_url:'https://museum.example/'+i+'.jpg'}));const checks=rows.map((x,i)=>({...a,id:x.id,image_url:x.image_url,sha256:i.toString(16).padStart(64,'0')}));return promote(rows,checks).ready;}],
    ['duplicates of audit records rejected',()=>{try{promote([r],[a,a],1);return false;}catch{return true;}}],
    ['distinct query-based museum previews accepted',()=>{const p='https://museum.example/_next/image?q=75&url=';const x={...r,image_url:p+'first.jpg'},y={...b,image_url:p+'second.jpg'};return promote([x,y],[{...a,image_url:x.image_url},{...ba,image_url:y.image_url}],2).ready;}],
    ['same preview with fragment rejected',()=>{const y={...b,image_url:r.image_url+'#detail'};return promote([r,y],[a,{...ba,image_url:y.image_url}],1).accepted.length===0;}],
    ['query aliases with identical bytes rejected',()=>{const y={...b,image_url:r.image_url+'?q=75'};return promote([r,y],[a,{...ba,image_url:y.image_url,sha256:a.sha256}],1).accepted.length===0;}],
    ['Corsica creation alone rejected',()=>!promote([{...r,category:'Corse',place_of_creation:'Corse'}],[a],1).ready],
    ['documented Corsica accepted',()=>promote([{...r,category:'Corse',geography:'France — Corse, Ajaccio',geography_verified:true,geography_evidence:'Notice',geography_evidence_url:'https://museum.example/1'}],[a],1).ready],
    ['combined Corse and cinema rejects absent cinema evidence',()=>!promote([{...r,category:'Affiches cinéma Corse',geography:'Corse',geography_verified:true,geography_evidence:'Notice',geography_evidence_url:'https://museum.example/1'}],[a],1).ready],
    ['combined Corse and cinema accepts both evidence sets',()=>promote([{...r,category:'Affiches cinéma Corse',geography:'Corse',geography_verified:true,geography_evidence:'Notice',geography_evidence_url:'https://museum.example/1',cinema_poster_verified:true,cinema_poster_evidence_url:'https://museum.example/1',dimensions_source:'https://museum.example/1'}],[a],1).ready],
    ['cinema generic size rejected',()=>!promote([{...r,category:'Affiches de cinéma'}],[a],1).ready],
    ['documented cinema accepted',()=>promote([{...r,category:'Affiches cinéma',cinema_poster_verified:true,cinema_poster_evidence_url:'https://museum.example/1',dimensions_source:'https://museum.example/1'}],[a],1).ready],
    ['no audit cannot be promoted',()=>promote([r],[],1).accepted.length===0],
    ['non-Corsican geography needs URL',()=>!promote([{...r,geography:'Normandie',geography_verified:true,geography_evidence:'Notice'}],[a],1).ready],
    ['non-Corsican geography accepts HTTPS evidence',()=>promote([{...r,geography:'Normandie',geography_verified:true,geography_evidence:'Notice',geography_evidence_url:'https://museum.example/notice'}],[a],1).ready],
    ['non-Corsican geography rejects HTTP evidence',()=>!promote([{...r,geography:'Normandie',geography_verified:true,geography_evidence:'Notice',geography_evidence_url:'http://museum.example/notice'}],[a],1).ready],
    ['notice aliases with host case rejected',()=>promote([r,{...b,source_url:'https://MUSEUM.example/1/?ref=x'}],[a,ba],1).accepted.length===0],
    ['cinema rejects noncanonical port evidence',()=>!promote([{...r,category:'Affiches cinéma',cinema_poster_verified:true,cinema_poster_evidence_url:'https://museum.example/1',dimensions_source:'https://museum.example:443/1'}],[a],1).ready],
    ['notice whitespace rejected',()=>!promote([{...r,source_url:'https://museum.example/with space'}],[a],1).ready],
    ...['artist','institution','category'].flatMap(field=>[undefined,'','  ',42].map(value=>['missing or invalid '+field+' '+String(value),()=>!promote([{...r,[field]:value}],[a],1).ready])),
    ['explicit unknown artist accepted',()=>promote([{...r,artist:'Auteur non identifié'}],[a],1).ready]
  ];
  for(const [name,fn] of cases)if(!fn())throw Error('FAIL '+name);
  return cases.length;
}
export {promote};
if(process.argv[2]==='--self-test')console.log(selfTest()+' tests synthétiques réussis');
else if(process.argv.length===5){
 const result=promote(JSON.parse(readFileSync(process.argv[2],'utf8')),JSON.parse(readFileSync(process.argv[3],'utf8')));
 console.log(JSON.stringify({ready:result.ready,accepted:result.accepted.length,rejected:result.rejected},null,2));
 if(!result.ready)process.exitCode=1;
 else writeFileSync(process.argv[4],JSON.stringify(result.accepted,null,2)+'\n',{encoding:'utf8',flag:'wx'});
}else if(process.argv[1]?.endsWith('/promote-reviewed.mjs')){console.error('Arguments : candidats.json audit.json sortie.json');process.exitCode=2;}
// Recette du 22 décembre 2026 : 14 tests des fonctions dans un moteur JS, données synthétiques.
// Lot réel blob 68cc7ca99bb1c9ec603d7b4b0ae8361ea7ee7ad0 : 0 acceptée(s), 100 rejetée(s).
// Motifs (non exclusifs) : {"droits":100,"décodage image":100,"dimensions":98}.
// Aucun audit réel fourni : DNS local en échec sur IIIF, requêtes web directes indisponibles.
// Documentation : https://api.artic.edu/docs/ ; https://github.com/art-institute-of-chicago/api-data
// Pas de test CLI Node, ni test navigateur lors de cette modification. Aucun déploiement.

// 2026-12-24 : 17 tests de fonctions synthétiques réussis dans un moteur JS ;
// correction du faux doublon des URL CMA à paramètres. Aucun audit binaire ni recette navigateur.

// 2026-12-26 : 8 cas synthétiques du nouveau prédicat testés isolément sous Node 22 et Chromium 144 (page mémoire). Pas de recette de la boutique ni de test HTTP : localhost bloqué ERR_BLOCKED_BY_ADMINISTRATOR. Pas de nouvel audit institutionnel.

// 2026-12-26 22h10 : aligne promotion, paquet et navigateur sur les URL de preuve géographique et la canonicalisation des notices. 27 assertions synthétiques sur les fonctions exactes en moteur JS, hors CLI et navigateur. API CMA v5 et politique CC0 consultées (https://openaccess-api.clevelandart.org/api/docs, https://www.clevelandart.org/open-access) ; endpoint groupé non accessible via web, DNS local curl 6. Chromium minimal expiré (124), aucun test navigateur V2 ou public. Aucune promotion de candidat ni publication.

// 2026-12-27 : promotion alignée sur le contrôle navigateur des champs auteur, institution et collection.
// 40 assertions synthétiques sur les fonctions exactes en moteur JS, hors CLI et navigateur.
// Lot réel 397858f7eb2a73d5daab39a8f12a5662f157aa57 sans nouvel audit : 0 acceptée(s), 100 rejetée(s) ; motifs {"droits":100,"décodage image":100,"dimensions":93,"auteur / institution / collection":6}.
// CMA v5 : https://openaccess-api.clevelandart.org/api/docs ; politique : https://www.clevelandart.org/open-access-api.
// Endpoint CMA groupé inaccessible via web et DNS local en échec. Aucun catalogue promu, aucun déploiement.

// 2026-12-27 16h10 : conditions Corse et cinéma cumulatives, alignées sur index.html.
// 42 tests synthétiques du code exact exécutés en V8, dont deux cas combinés supplémentaires.
// Chromium Playwright : page mémoire minimale réussie ; navigation HTTP locale minimale bloquée ERR_BLOCKED_BY_ADMINISTRATOR. Pas de recette V2 ni publique.
// API AIC : DNS local curl 6 ; quatre notices et URL IIIF inaccessibles via web. Documentation https://api.artic.edu/docs/ accessible.
// Aucune image réelle validée, aucun catalogue promu, aucun déploiement. IA suspendue.

// 2026-12-28 09h10 : justificatif HTTPS des dimensions obligatoire pour toute œuvre,
// comme dans index.html. 47/47 assertions synthétiques sur les fonctions exactes en moteur JS ;
// ni CLI Node complète, ni navigateur V2/public exécutés. API CMA groupée inaccessible via web,
// DNS local en échec. Politique CC0 : https://www.clevelandart.org/open-access-api
// Aucun catalogue promu, aucun déploiement, aucune dépense, IA suspendue.
