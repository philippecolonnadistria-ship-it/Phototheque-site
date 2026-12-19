// Run: node check-catalogue.mjs catalogue-validated.json 100
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
export function validate(rows, minimum=100) {
  assert(Array.isArray(rows), 'Catalogue must be an array');
  const errors=[], ids=new Set(), images=new Set();
  for (const [i,r] of rows.entries()) {
    const fail=m=>errors.push('Record '+(i+1)+': '+m);
    if (!r || typeof r!=='object') {fail('invalid record');continue;}
    for(const k of ['title_fr','title_original','artist']) if(typeof r[k]!=='string'||!r[k].trim()) fail('missing '+k);
    if(r.rights_verified!==true || r.image_verified!==true) fail('verification incomplete');
    if(!r.id || ids.has(String(r.id))) fail('missing or duplicate ID');
    ids.add(String(r.id));
    if(typeof r.image_url!=='string'||!r.image_url.startsWith('https://')||images.has(r.image_url)) fail('invalid or duplicate image');
    images.add(r.image_url);
    for(const k of ['source_url','rights_url']) {try {if(new URL(r[k]).protocol!=='https:')fail('invalid '+k)}catch{fail('missing '+k)}}
  }
  if(rows.length<minimum) errors.push('Only '+rows.length+' records; minimum '+minimum);
  return errors;
}
if(process.argv[2]==='--self-test'){
 const row={id:'test',title_fr:'Test',title_original:'Test',artist:'Test',rights_verified:true,image_verified:true,image_url:'https://example.org/a.jpg',source_url:'https://example.org/a',rights_url:'https://example.org/rights'};
 assert.deepEqual(validate([row],1),[]);
 assert(validate([row,row],2).length>=2);
 assert(validate([],100).length===1);
 assert(validate([{...row,rights_verified:false}],1).length===1);
 console.log('4 synthetic unit checks passed');
}else{
 const minimum=Number(process.argv[3]??100);
 assert(Number.isSafeInteger(minimum)&&minimum>0,'Invalid minimum');
 const errors=validate(JSON.parse(readFileSync(process.argv[2]??'catalogue-validated.json','utf8')),minimum);
 console.log(errors.length?errors.join('\n'):'Structural gate passed; manual rights and image evidence still required.');
 process.exitCode=errors.length?1:0;
}
