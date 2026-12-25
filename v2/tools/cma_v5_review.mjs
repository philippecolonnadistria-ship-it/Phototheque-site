// La Fifoutheque — import préparatoire Cleveland Museum of Art, API 5.0 (17 décembre 2026).
// Documentation : https://openaccess-api.clevelandart.org/api/docs
// Politique CC0 : https://www.clevelandart.org/open-access
// Usage local : node cma_v5_review.mjs export.json 2026-12-23 > candidates.json
// Autotests : node cma_v5_review.mjs --self-test
// 2026-12-23 : 10 tests synthétiques réussis dans un moteur JS ; CLI Node et navigateur non testés.
// 2026-12-25 : contrôle d'identité inventaire/notice/CDN et dédoublonnage par inventaire ; 15 tests synthétiques sur fonctions exactes dans moteur JS. CLI et navigateur V2 non testés.
// Accès direct API CMA en échec DNS local et via lecteur web ; Chromium minimal expiré (124). Sources : https://www.clevelandart.org/open-access et https://openaccess-api.clevelandart.org/api/docs.
// Aucun accès réseau, publication ou mise à jour de catalogue automatique.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
export function cmaCandidates(payload, sourceDate) {
  if (!Array.isArray(payload?.data) || !/^\d{4}-\d{2}-\d{2}$/.test(sourceDate)) throw Error('Export et date obligatoires');
  const str=v=>typeof v==='string'?v.trim():'';
  const notice=v=>typeof v==='string'&&/^https:\/\/(?:www\.)?clevelandart\.org\/art\/[A-Za-z0-9._-]+\/?$/.test(v)?v:null;
  const asset=v=>typeof v==='string'&&/^https:\/\/openaccess-cdn\.clevelandart\.org\/[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+\.jpe?g$/i.test(v)?v:null;
  const ids=new Map(),images=new Map(),accessions=new Map();
  const accessionKey=a=>str(a?.accession_number).toLowerCase();
  // URL values have already passed the strict notice/asset validators.
  const matchesAccession=(url,accession,kind)=>{if(!url||!accession)return false;const parts=url.slice(8).split('/').filter(Boolean);return (kind==='notice'?parts[2]:parts[1])?.toLowerCase()===accession;};
  for(const a of payload.data){
    const id=String(a?.id??''),image=asset(a?.images?.web?.url);
    ids.set(id,(ids.get(id)||0)+1);
    const accession=accessionKey(a);if(accession)accessions.set(accession,(accessions.get(accession)||0)+1);
    if(image)images.set(image,(images.get(image)||0)+1);
  }
  const records=[],rejected=[];
  for(const a of payload.data){
    const id=String(a?.id??''),image=asset(a?.images?.web?.url),source=notice(a?.url);
    const accession=accessionKey(a);
    const reason=!/^[1-9]\d*$/.test(id)||!accession?'identifiant invalide':ids.get(id)!==1?'identifiant dupliqué':accessions.get(accession)!==1?'inventaire dupliqué':a?.share_license_status!=='CC0'?'image non déclarée CC0':!image||!source||!str(a?.title)?'notice ou image manquante':images.get(image)!==1?'image dupliquée':!matchesAccession(source,accession,'notice')||!matchesAccession(image,accession,'image')?'inventaire incohérent entre notice et aperçu':!str(a?.measurements)?'dimensions absentes':null;
    if(reason){rejected.push({id,reason});continue;}
    records.push({id:'cma-'+id,institution:'Cleveland Museum of Art',accession:str(a.accession_number),title_original:str(a.title_in_original_language)||str(a.title),title_source:str(a.title),title_fr:null,title_fr_reviewed:false,original_dimensions:str(a.measurements),dimensions_verified:false,source_url:source,rights_url:'https://www.clevelandart.org/open-access',rights_verified:false,institutional_license_reported:'CC0',source_api:'https://openaccess-api.clevelandart.org/api/artworks/'+id,source_date:sourceDate,image_url:image,image_verified:false,image_print_url:matchesAccession(asset(a.images?.print?.url),accession,'image')?asset(a.images?.print?.url):null,category:null,geography:null,geography_verified:false,geography_evidence:null,culture_source:a.culture??null,source_type:str(a.type)||null,status:'review-only'});
  }
  return {name:'La Fifoutheque',status:'review-only',source_date:sourceDate,records,rejected};
}
export function selfTest(){
 const fixture={id:123,accession_number:'TEST.1',share_license_status:'CC0',title:'Test title',title_in_original_language:'Original test',measurements:'sheet: 25 x 30 cm',url:'https://clevelandart.org/art/TEST.1',images:{web:{url:'https://openaccess-cdn.clevelandart.org/TEST.1/test_web.jpg'}},culture:['France']};
 const run=data=>cmaCandidates({data},'2026-12-23');
 const tests=[
 ['candidate accepted only for review',()=>run([fixture]).records.length===1&&run([fixture]).records[0].rights_verified===false&&run([fixture]).records[0].image_verified===false],
 ['original and source title preserved',()=>run([fixture]).records[0].title_original==='Original test'&&run([fixture]).records[0].title_source==='Test title'],
 ['culture not depicted location',()=>run([fixture]).records[0].geography===null],
 ['copyright rejected',()=>run([{...fixture,share_license_status:'Copyrighted'}]).records.length===0],
 ['duplicate ID rejected',()=>run([fixture,fixture]).records.length===0],
 ['duplicate image rejected',()=>run([fixture,{...fixture,id:124}]).records.length===0],
 ['external URL rejected',()=>run([{...fixture,images:{web:{url:'https://example.com/image.jpg'}}}]).records.length===0],
 ['missing measurements rejected',()=>run([{...fixture,measurements:null}]).records.length===0],
 ['no French title fabricated',()=>run([fixture]).records[0].title_fr===null],
 ['invalid payload rejected',()=>{try{cmaCandidates({},'2026-12-23');return false}catch{return true}}],
 ['same inventory different ID and image rejected',()=>run([fixture,{...fixture,id:124,images:{web:{url:'https://openaccess-cdn.clevelandart.org/TEST.1/other.jpg'}}}]).records.length===0],
 ['notice inventory mismatch rejected',()=>run([{...fixture,url:'https://clevelandart.org/art/TEST.2'}]).records.length===0],
 ['preview inventory mismatch rejected',()=>run([{...fixture,images:{web:{url:'https://openaccess-cdn.clevelandart.org/TEST.2/test_web.jpg'}}}]).records.length===0],
 ['print inventory mismatch discarded',()=>run([{...fixture,images:{...fixture.images,print:{url:'https://openaccess-cdn.clevelandart.org/TEST.2/test_print.jpg'}}}]).records[0].image_print_url===null],
 ['matching print image preserved',()=>run([{...fixture,images:{...fixture.images,print:{url:'https://openaccess-cdn.clevelandart.org/TEST.1/test_print.jpg'}}}]).records[0].image_print_url==='https://openaccess-cdn.clevelandart.org/TEST.1/test_print.jpg']
 ];
 const failures=tests.filter(([,f])=>!f()).map(([n])=>n);if(failures.length)throw Error(failures.join(', '));return tests.length;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
 if (process.argv[2] === '--self-test') console.log(selfTest()+' tests synthétiques réussis');
 else console.log(JSON.stringify(cmaCandidates(JSON.parse(readFileSync(process.argv[2],'utf8')),process.argv[3]),null,2));
}
