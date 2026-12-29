// La Fifoutheque — inventaire transversal des dossiers de revue, sans fusion ni publication.
// node v2/tools/review-identity-inventory.mjs v2/review/fichier1.json v2/review/fichier2.json
// Les rapprochements sont des propositions : vérifier les conflits et les notices avant toute promotion.
// Ne transmet aucun indicateur de validation entre fiches. Ne vérifie pas les droits ou les images.
// 2026-12-24 : 6 contrôles synthétiques réussis dans un moteur JS ; CLI Node non exécutée.
// DNS API CMA en échec ; Chromium minimal ERR_BLOCKED_BY_ADMINISTRATOR. Aucun test navigateur V2 ou public.
// Politique et API actuelle : https://www.clevelandart.org/open-access ; https://openaccess-api.clevelandart.org/api/docs
import {readFileSync} from 'node:fs';
function inventory(batches) {
  const clean=x=>typeof x==='string'?x.trim():'';
  const notice=x=>{const m=/^https:\/\/([a-z0-9.-]+)(\/[^?#\s]*)?(\?[^#\s]*)?(?:#[^\s]*)?$/i.exec(clean(x));if(!m)return '';const host=m[1].toLowerCase().replace(/^www\./,'');let p=(m[2]||'').replace(/\/+$/,'');if(host==='loc.gov')p=p.replace(/^\/pictures\/item\//,'/item/');if(host==='parismuseescollections.paris.fr')p=p.replace(/^\/[a-z]{2}\/node\//,'/node/');return host+p+(m[3]||'');};
  const institution=r=>{const s=notice(r.source_url);for(const h of ['clevelandart.org','parismuseescollections.paris.fr','artic.edu','loc.gov','metmuseum.org','artsmia.org'])if(s.startsWith(h+'/'))return h;return clean(r.institution).toLowerCase();};
  const rejected=r=>r.promote===false&&r.review_status==='rejected'||/^(rejected|exclu|excluded|refusé)\b/i.test(clean(r.review_status??r.status));
  const rows=[], ignoredFiles=[], skippedRows=[];
  for(const [file,input] of Object.entries(batches)){
    const list=Array.isArray(input)?input:input?.records??input?.candidates??input?.rows;
    if(!Array.isArray(list)){ignoredFiles.push({file,reason:'no candidate array'});continue;}
    let ignored=0;
    for(const [index,r] of list.entries()){if(!r||!clean(r.id)||!clean(r.title_original)||!notice(r.source_url)){ignored++;continue;}rows.push({file,index,r});}
    if(ignored)skippedRows.push({file,count:ignored});
  }
  const parents=rows.map((_,i)=>i);
  const root=i=>{while(parents[i]!==i){parents[i]=parents[parents[i]];i=parents[i];}return i;};
  const keys=new Map();
  for(const [i,{r}] of rows.entries()){
    const acc=clean(r.accession??r.accession_number).toLowerCase(),inst=institution(r),url=notice(r.source_url);
    const aliases=['id:'+clean(r.id),'notice:'+url];if(acc&&inst)aliases.push('accession:'+inst+':'+acc);
    for(const k of aliases){if(keys.has(k))parents[root(i)]=root(keys.get(k));else keys.set(k,i);}
  }
  const groups=new Map();for(const [i,row] of rows.entries()){const k=root(i);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(row);}
  const documentary=r=>!rejected(r)&&r.rights_verified===true&&r.dimensions_verified===true&&r.title_fr_reviewed===true;
  // Only reconcile explicit width/height evidence; never infer orientation from a bare pair.
  const dimensions=r=>{
    const raw=clean(r.original_dimensions);
    const valid=x=>typeof x==='number'&&Number.isFinite(x)&&x>0;
    const canonical=(w,h)=>w+'x'+h+':explicit-wh';
    const numeric=[r.original_width_cm,r.original_height_cm].every(valid)?canonical(r.original_width_cm,r.original_height_cm):'';
    const m=/^(\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*cm\s*\(([^()]*)\)$/iu.exec(raw);
    let labeled='';
    if(m){
      const parts=m[3].split(/[,;]/).map(v=>v.trim().toLowerCase());
      const orientation=parts.filter(v=>/^(?:hauteur|largeur)\s*[x×]\s*(?:hauteur|largeur)$/u.test(v)).map(v=>v.replace(/\s+/g,'').replace('×','x'));
      const other=parts.filter(v=>!/^(?:hauteur|largeur)\s*[x×]\s*(?:hauteur|largeur)$/u.test(v));
      const a=Number(m[1].replace(',','.')),b=Number(m[2].replace(',','.'));
      if(orientation.length===1&&other.length===1&&/^(?:hors|sans) cadre$/u.test(other[0])&&valid(a)&&valid(b)){
        if(orientation[0]==='hauteurxlargeur')labeled=canonical(b,a);
        if(orientation[0]==='largeurxhauteur')labeled=canonical(a,b);
      }
    }
    if(numeric&&labeled&&numeric!==labeled)return 'contradictory:'+numeric+':'+labeled;
    return numeric||labeled||raw;
  };
  const field=(r,k)=>k==='original_dimensions'?dimensions(r):clean(r[k]);
  const identityGroups=[...groups.values()].map(g=>({
    ids:[...new Set(g.map(x=>x.r.id))],
    occurrences:g.map(({file,index,r})=>({file,index,id:r.id,source_url:r.source_url,image_url:r.image_url??null,rights_verified:r.rights_verified===true,dimensions_verified:r.dimensions_verified===true,title_fr_reviewed:r.title_fr_reviewed===true,image_verified:r.image_verified===true,rejected:rejected(r)})),
    conflicts:['title_original','title_fr','original_dimensions','geography','image_url'].filter(k=>new Set(g.map(x=>field(x.r,k)).filter(Boolean)).size>1||(k==='original_dimensions'&&g.some(x=>dimensions(x.r).startsWith('contradictory:')))),
    blockedByRejection:g.some(x=>rejected(x.r)),
    auditCandidates:g.filter(({r})=>documentary(r)&&notice(r.image_url)&&notice(r.rights_url||r.rights_source)&&notice(r.dimensions_source)&&clean(r.title_fr)&&clean(r.artist)&&clean(r.original_dimensions)).map(({file,index,r})=>({file,index,id:r.id,source_url:r.source_url,image_url:r.image_url,title_fr:r.title_fr,category:r.category??null}))
  }));
  // A single asset may appear under several institutional identities.
  // Keep the identities distinct, quarantine the shared asset, and never
  // infer equivalence of different proxy query strings.
  const assetGroups=new Map(),manifestGroups=new Map();
  const register=(map,key,g)=>{if(!key)return;if(!map.has(key))map.set(key,new Set());map.get(key).add(g);};
  const imageIdentity=v=>{const m=/^https:\/\/([a-z0-9.-]+\.[a-z]{2,})(\/[^?#\s]*)?(\?[^#\s]*)?(?:#[^\s]*)?$/i.exec(clean(v));return m&&!clean(v).includes('\\')?'https://'+m[1].toLowerCase()+(m[2]||'/')+(m[3]||''):'';};
  const parisManifest=v=>{const m=/^https:\/\/apicollections\.parismusees\.paris\.fr\/iiif\/([0-9]+)\/manifest\/?$/i.exec(clean(v));return m?'paris:'+m[1]:'';};
  for(const [i,g] of [...groups.values()].entries()){
    const output=identityGroups[i];
    for(const {r} of g){
      register(assetGroups,imageIdentity(r.image_url),output);
      if(institution(r)==='parismuseescollections.paris.fr')register(manifestGroups,parisManifest(r.iiif_manifest||r.manifest_url),output);
    }
  }
  for(const [map,reason] of [[assetGroups,'shared_image_across_identities'],[manifestGroups,'shared_manifest_across_identities']]){
    for(const set of map.values())if(set.size>1)for(const g of set)if(!g.conflicts.includes(reason))g.conflicts.push(reason);
  }
  const eligible=g=>!g.blockedByRejection&&!g.conflicts.length;
  const readyForImageAudit=identityGroups.filter(g=>eligible(g)&&g.auditCandidates.length).map(g=>g.auditCandidates[0]);
  return {inputFiles:Object.keys(batches).length,ignoredFiles,skippedRows,occurrences:rows.length,distinctIdentityGroups:groups.size,duplicateOccurrences:rows.length-groups.size,groupsWithDocumentaryReview:identityGroups.filter(g=>!g.blockedByRejection&&g.occurrences.some(x=>x.rights_verified&&x.dimensions_verified&&x.title_fr_reviewed)).length,groupsWithAllFlagsOnSameRecord:identityGroups.filter(g=>eligible(g)&&g.occurrences.some(x=>x.rights_verified&&x.dimensions_verified&&x.title_fr_reviewed&&x.image_verified)).length,readyForImageAudit,withheldConflicts:identityGroups.filter(g=>g.conflicts.length||g.blockedByRejection).map(g=>({ids:g.ids,conflicts:g.conflicts,blockedByRejection:g.blockedByRejection})),duplicates:identityGroups.filter(g=>g.occurrences.length>1)};
}
function extraSelfTest(inventory){
 const r={id:'a',institution:'Cleveland Museum of Art',accession:'X.1',source_url:'https://www.clevelandart.org/art/X.1',title_original:'Original',title_fr:'Titre',artist:'Artiste',original_dimensions:'10 × 20 cm',original_width_cm:10,original_height_cm:20,rights_verified:true,dimensions_verified:true,title_fr_reviewed:true,rights_url:'https://www.clevelandart.org/open-access',dimensions_source:'https://www.clevelandart.org/art/X.1',image_url:'https://example.org/a.jpg'};
 const test=(ok,msg)=>{if(!ok)throw Error(msg)};
 test(inventory({a:{rows:[r]}}).readyForImageAudit.length===1,'rows wrapper');
 test(inventory({a:{rows:[{id:'a',notice:r.source_url}]},b:{summary:1}}).skippedRows[0].count===1,'queue summary not candidate');
 test(inventory({a:[r],b:[{...r,original_dimensions:'10 x 20 cm (L × H)'}]}).readyForImageAudit.length===1,'explicit identical dimensions');
 test(inventory({a:[r],b:[{...r,original_height_cm:21}]}).readyForImageAudit.length===0,'real dimensional conflict');
 test(inventory({a:[r],b:[{...r,review_status:'rejected'}]}).readyForImageAudit.length===0,'rejected alias');
 test(inventory({a:[{...r,dimensions_source:''}]}).readyForImageAudit.length===0,'missing evidence');
 test(inventory({a:[r],b:[{...r,image_url:'https://example.org/b.jpg'}]}).readyForImageAudit.length===0,'different image needs review');
 const explicit={...r,original_width_cm:79.8,original_height_cm:99,original_dimensions:'99 × 79,8 cm (hors cadre, hauteur × largeur)'};
  const textOnly={...explicit,original_width_cm:undefined,original_height_cm:undefined};
  test(inventory({a:[explicit],b:[textOnly]}).readyForImageAudit.length===1,'same dimensions with French explicit orientation');
  test(inventory({a:[explicit],b:[{...textOnly,original_dimensions:'79.8 x 99 cm (largeur x hauteur, sans cadre)'}]}).readyForImageAudit.length===1,'equivalent width-first notation');
  test(inventory({a:[explicit],b:[{...textOnly,original_dimensions:'99 × 79,8 cm (sans cadre ; ordre de la notice)'}]}).readyForImageAudit.length===0,'unknown orientation remains a conflict');
  test(inventory({a:[explicit],b:[{...textOnly,original_dimensions:'99 × 79,8 cm (avec cadre, hauteur × largeur)'}]}).readyForImageAudit.length===0,'framed measurements not equated');
  test(inventory({a:[explicit],b:[{...explicit,original_height_cm:98}]}).readyForImageAudit.length===0,'contradictory explicit fields remain conflict');
  test(inventory({a:[{...explicit,original_height_cm:98}]}).readyForImageAudit.length===0,'single contradictory record blocked');
  test(inventory({a:[explicit],b:[{...textOnly,original_dimensions:'99 × 79,8 cm (hors cadre, largeur × hauteur)'}]}).readyForImageAudit.length===0,'reversed orientation remains conflict');
  const sibling={...r,id:'b',accession:'X.2',source_url:'https://clevelandart.org/art/X.2'};
  const shared=inventory({a:[r],b:[sibling]});
  test(shared.distinctIdentityGroups===2&&shared.readyForImageAudit.length===0&&shared.withheldConflicts.every(g=>g.conflicts.includes('shared_image_across_identities')),'shared image quarantines two identities');
  test(inventory({a:[{...r,image_verified:true}],b:[{...sibling,image_verified:true}]}).groupsWithAllFlagsOnSameRecord===0,'conflicted images excluded from fully flagged count');
  test(inventory({a:[r],b:[{...sibling,image_url:r.image_url+'#detail'}]}).readyForImageAudit.length===0,'fragments do not change asset identity');
  test(inventory({a:[r],b:[{...sibling,image_url:r.image_url+'?variant=other'}]}).readyForImageAudit.length===2,'different query not assumed same binary');
  const p={...r,id:'p1',accession:'P1',institution:'Paris Musées',source_url:'https://parismuseescollections.paris.fr/fr/node/123',iiif_manifest:'https://apicollections.parismusees.paris.fr/iiif/456/manifest'};
  const q={...p,id:'p2',accession:'P2',source_url:'https://parismuseescollections.paris.fr/fr/node/124',image_url:'https://example.org/b.jpg'};
  test(inventory({a:[p],b:[q]}).withheldConflicts.every(g=>g.conflicts.includes('shared_manifest_across_identities'))&&inventory({a:[p],b:[q]}).readyForImageAudit.length===0,'shared Paris manifest not counted twice before review');
  test(inventory({a:[p],b:[{...p,id:'alias'}]}).readyForImageAudit.length===1,'aliases of one identity do not trigger shared manifest conflict');
  return 20;
}
function selfTest(){
const r={id:'a',institution:'Cleveland Museum of Art',accession:'X.1',source_url:'https://www.clevelandart.org/art/X.1',title_original:'Original',title_fr:'Titre',image_url:'https://example.org/a.jpg'};
const test=(ok,msg)=>{if(!ok)throw Error(msg)};
test(inventory({a:[r],b:[{...r,id:'b',source_url:'https://clevelandart.org/art/X.1/'}]}).distinctIdentityGroups===1,'source alias');
test(inventory({a:[r],b:[{...r,id:'b',source_url:'https://clevelandart.org/art/other'}]}).distinctIdentityGroups===1,'accession alias');
test(inventory({a:[r,{...r,id:'b',accession:'X.2',source_url:'https://clevelandart.org/art/X.2'}]}).distinctIdentityGroups===2,'different identity even with same image URL');
test(inventory({a:[{...r,rights_verified:true,dimensions_verified:true,title_fr_reviewed:true}],b:[{...r,image_verified:true}]}).groupsWithAllFlagsOnSameRecord===0,'no evidence stitching');
test(inventory({a:[r],b:[{...r,title_fr:'Different'}]}).duplicates[0].conflicts.includes('title_fr'),'conflicting title');
test(inventory({a:[{id:'audit-only'}]}).occurrences===0,'not a candidate');
return 6;
}
export {inventory,selfTest};
const paths=process.argv.slice(2);if(paths[0]==='--self-test'){console.log((selfTest()+extraSelfTest(inventory))+' tests synthétiques réussis');}else if(paths.length){console.log(JSON.stringify(inventory(Object.fromEntries(paths.map(p=>[p,JSON.parse(readFileSync(p,'utf8'))]))),null,2));}

// Résultat constaté sur les cinq fichiers suivants (aucune promotion) :
// ["v2/review/aic-100-crosschecked-2026-12-22.json","v2/review/cma-notices-2026-12-24.json","v2/review/cma-landscapes-2026-12-24-batch02.json","v2/review/paris-musees-loc-2026-12-24.json","v2/review/paris-musees-corse-et-cinema-2026-12-24.json"]
// {"inputFiles":5,"occurrences":119,"distinctIdentityGroups":115,"duplicateOccurrences":4,"groupsWithDocumentaryReview":9,"groupsWithAllFlagsOnSameRecord":0,"duplicates":[{"ids":["cma-accession-1960.81"],"occurrences":2,"conflicts":[]},{"ids":["pm-PPD3577","pm-231618"],"occurrences":2,"conflicts":["original_dimensions","geography","image_url"]},{"ids":["pm-PPD3576","pm-231617"],"occurrences":2,"conflicts":["original_dimensions","geography"]},{"ids":["loc-2007676113"],"occurrences":2,"conflicts":[]}]}

// 2026-12-27 : wrappers rows, compteurs de lignes ignorées, blocage des alias rejetés,
// rapprochement des dimensions numériques explicitement orientées, file d'audit sans conflit.
// 7 assertions nouvelles exécutées dans un moteur JS ; ni CLI Node ni navigateur V2 testé.

// 2026-12-28 : normalisation stricte des mesures hors cadre explicitement orientées,
// sans déduire l'orientation d'une paire brute. 20 assertions synthétiques dans un moteur JS.
// Notice CMA 1958.39 : 99 (H) × 79,8 (L) cm hors cadre, https://www.clevelandart.org/art/1958.39.
// Notice CMA 2011.73 : 53,3 (H) × 63,5 (L) cm hors cadre, https://www.clevelandart.org/art/2011.73.
// Le lieu représenté reste une preuve distincte. Aucune promotion ni validation image.
// DNS CMA indisponible localement ; Chromium minimal délai dépassé (124), aucun test navigateur V2/public.

// 2026-12-29 : les images ou manifestes Paris Musées partagés entre identités distinctes bloquent la file d’audit ; pas de fusion automatique. Les groupes en conflit ne sont plus comptés parmi les fiches portant tous les indicateurs. 26 assertions synthétiques sur le code exact (moteur JS), pas de recette navigateur V2. Réseau CMA : DNS local en échec, API directe web inaccessible. Aucun catalogue promu.
