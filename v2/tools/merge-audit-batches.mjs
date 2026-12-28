// La Fifoutheque — consolidation locale des rapports d'audit par lots, sans réseau.
// node v2/tools/merge-audit-batches.mjs --self-test
// node v2/tools/merge-audit-batches.mjs file.json sortie-audit.json reste.json rapport1.json rapport2.json ...
// Utiliser une file d'audit fraîche et uniquement les rapports de cette campagne.
// La dernière preuve (y compris échec) prévaut ; conflit à même date = nouvelle vérification.
// Aucun droit ni image n'est approuvé par ce module. Le seuil de promotion demeure indépendant.
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
function mergeAudit(queue,batches){
  const rows=x=>Array.isArray(x)?x:x?.records;
  const key=r=>JSON.stringify([r.id,r.image_url]);
  const identity=r=>r&&typeof r.id==='string'&&r.id.trim()===r.id&&r.id.length>0&&typeof r.image_url==='string'&&/^https:\/\/[^/\s]+\/\S+$/.test(r.image_url);
  const date=r=>typeof r.checked_at==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)$/.test(r.checked_at)?Date.parse(r.checked_at):NaN;
  const valid=r=>r.ok===false||(r.ok===true&&[r.width,r.height,r.bytes].every(n=>Number.isSafeInteger(n)&&n>0)&&typeof r.sha256==='string'&&/^[a-f0-9]{64}$/i.test(r.sha256));
  const q=rows(queue); if(!Array.isArray(q)||!Array.isArray(batches))throw Error('Tableaux attendus');
  const keys=new Map(), ids=new Set(), newest=new Map();let ignored=0;
  for(const r of q){if(!identity(r)||ids.has(r.id))throw Error('Identifiant de file absent ou dupliqué');ids.add(r.id);keys.set(key(r),r);}
  for(const batch of batches){
    const records=rows(batch);if(!Array.isArray(records))throw Error('Rapport invalide');
    for(const a of records){
      if(!identity(a))throw Error('Identité audit invalide');
      const k=key(a);if(!keys.has(k)){ignored++;continue;}
      const t=date(a);if(!Number.isFinite(t)||!valid(a))throw Error('Preuve audit invalide : '+a.id);
      // Preserve exact audit source values; ignore non-evidentiary extra fields.
      const evidence={id:a.id,image_url:a.image_url,checked_at:a.checked_at,ok:a.ok,...(a.ok?{width:a.width,height:a.height,bytes:a.bytes,sha256:a.sha256.toLowerCase()}:{error:String(a.error??'Échec non précisé').slice(0,1000)})};
      const prev=newest.get(k);
      if(!prev||t>prev.t)newest.set(k,{t,evidence,conflict:false});
      else if(t===prev.t){
        const comparable=x=>JSON.stringify({...x,checked_at:''});
        if(comparable(evidence)!==comparable(prev.evidence))prev.conflict=true;
      }
    }
  }
  const audit=[],pending=[],conflicts=[];
  for(const r of q){const a=newest.get(key(r));if(a?.conflict){conflicts.push(r.id);pending.push(r);continue;}if(a)audit.push(a.evidence);if(!a?.evidence.ok)pending.push(r);}
  return {audit,pending,conflicts,ignored,passed:audit.filter(a=>a.ok).length};
}
function selfTest(){
 const r={id:'a',image_url:'https://museum.example/a.jpg'}, s={id:'b',image_url:'https://museum.example/b.jpg'};
 const a={...r,ok:true,checked_at:'2026-12-28T10:00:00Z',width:10,height:20,bytes:100,sha256:'a'.repeat(64)};
 const b={...a,...s,sha256:'b'.repeat(64)};
 const fail={...r,ok:false,checked_at:'2026-12-28T11:00:00Z',error:'DNS'};
 const cases=[
  ()=>mergeAudit([r,s],[[a],[b]]).passed===2,
  ()=>mergeAudit([r,s],[[a]]).pending[0]===s,
  ()=>mergeAudit([r],[[a],[fail]]).passed===0,
  ()=>mergeAudit([r],[[fail],[a]]).audit[0].ok===false,
  ()=>mergeAudit([r],[[a,a]]).passed===1,
  ()=>mergeAudit([r],[[a,{...a,sha256:'b'.repeat(64)}]]).conflicts.length===1,
  ()=>mergeAudit([r],[[a,{...a,sha256:'b'.repeat(64)},fail]]).conflicts.length===0,
  ()=>mergeAudit([r],[[b]]).ignored===1,
  ()=>mergeAudit({records:[r]},[{records:[a]}]).passed===1,
  ()=>mergeAudit([r],[[{...a,image_url:'https://museum.example/new.jpg'}]]).passed===0,
  ()=>mergeAudit([r],[[a,{...a,checked_at:'2026-12-28T10:00:00+00:00'}]]).passed===1,
  ()=>{try{mergeAudit([r,r],[]);return false}catch{return true}},
  ()=>{try{mergeAudit([r],[[{...a,width:0}]]);return false}catch{return true}},
  ()=>{try{mergeAudit([r],[[{...a,checked_at:'bad'}]]);return false}catch{return true}},
  ()=>mergeAudit([],[]).pending.length===0,
  ()=>{const q=Array.from({length:20000},(_,i)=>({id:String(i),image_url:'https://museum.example/'+i+'.jpg'}));return mergeAudit(q,[]).pending.length===20000;}
 ];
 cases.forEach((f,i)=>{if(!f())throw Error('FAIL '+i)});
 return cases.length;
}
export {mergeAudit};
if(process.argv[2]==='--self-test')console.log(selfTest()+' tests synthétiques réussis');
else if(process.argv[1]?.endsWith('/merge-audit-batches.mjs')){
 const [queue,out,pending,...reports]=process.argv.slice(2);
 if(!queue||!out||!pending||!reports.length||out===pending||existsSync(out)||existsSync(pending))throw Error('Arguments ou chemins de sortie invalides (aucun écrasement)');
 const read=p=>JSON.parse(readFileSync(p,'utf8'));
 const result=mergeAudit(read(queue),reports.map(read));
 writeFileSync(out,JSON.stringify(result.audit,null,2)+'\n',{flag:'wx'});
 writeFileSync(pending,JSON.stringify(result.pending,null,2)+'\n',{flag:'wx'});
 console.log(JSON.stringify({passed:result.passed,pending:result.pending.length,ignored:result.ignored,conflicts:result.conflicts}));
}
// 2026-12-28 : 16/16 assertions synthétiques sur les fonctions exactes en V8, dont file 20 000 entrées. CLI Node non testée.
// API CMA : politique CC0 officielle https://www.clevelandart.org/open-access-api vérifiée ; endpoint direct inaccessible via web et DNS local curl 6.
// Aucun audit d'image réelle, aucune promotion, aucun test navigateur V2 ou public, aucun déploiement. IA suspendue.
