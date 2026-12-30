import assert from 'node:assert/strict';
import {collect} from './met-candidates.mjs';
async function runTests(assert,collect){
 const valid=id=>({objectID:id,isPublicDomain:true,title:'Paysage',primaryImage:'https://images.metmuseum.org/full.jpg',primaryImageSmall:'https://images.metmuseum.org/small.jpg',objectURL:'https://www.metmuseum.org/art/collection/search/'+id});
 const calls=[];
 const make=(page,objects)=>async(url,options)=>{calls.push(url);assert(options.redirect==='error','redirect blocked');if(url.includes('/search?'))return {ok:true,json:async()=>page};const id=Number(url.split('/').pop());const item=objects[id];if(item instanceof Error)throw item;return {ok:true,json:async()=>item};};
 const pause=async()=>{};
 let n=0;
 let r=await collect({offset:100,limit:500,query:'Corse & mer',request:make({total:1200,objectIDs:[1,2,3]},{1:valid(1),2:new Error('DNS'),3:valid(3)}),pause});
 assert(calls[0].includes('v1.1/search?')&&calls[0].includes('q=Corse%20%26%20mer')&&calls[0].includes('limit=500'),'current endpoint and encoding');n++;
 assert(r.nextOffset===101&&r.processed===1&&r.errors[0].id===2&&r.candidates.length===1&&!r.done,'resume exactly failed position');n++;
 assert(!calls.some(u=>u.endsWith('/3')),'no requests after failure');n++;
 r=await collect({offset:101,query:'',departmentId:11,request:make({total:104,objectIDs:[2,2,3]},{2:valid(2),3:{...valid(3),isPublicDomain:false}}),pause});
 assert(calls.some(u=>u.includes('departmentId=11')&&!u.includes('&q='))&&r.nextOffset===104&&r.done&&r.candidates.length===1,'filter only, duplicates and rights');n++;
 r=await collect({request:make({total:1,objectIDs:[1]},{1:valid(9)}),pause});
 assert(r.nextOffset===0&&r.errors.length===1&&r.candidates.length===0,'reject mismatched identity');n++;
 r=await collect({request:make({total:0,objectIDs:null},{}),pause});
 assert(r.done&&r.candidates.length===0,'empty collection');n++;
 r=await collect({offset:9999,limit:1,request:make({total:20001,objectIDs:[1]},{1:valid(1)}),pause});
 assert(r.done&&r.truncatedBySearchLimit&&r.nextOffset===10000,'explicit search ceiling');n++;
 for(const invalid of [{total:50,objectIDs:[]},{total:1,objectIDs:[0]},{total:'1',objectIDs:[1]}]){
  let rejected=false;try{await collect({request:make(invalid,{}),pause});}catch{rejected=true;}assert(rejected,'reject malformed response');n++;
 }
 let rejected=false;try{await collect({offset:9999,limit:2,request:make({},{}),pause});}catch{rejected=true;}assert(rejected,'reject limit crossing');n++;
 return n;
}
console.log((await runTests(assert.ok,collect))+' scénarios unitaires réussis');
