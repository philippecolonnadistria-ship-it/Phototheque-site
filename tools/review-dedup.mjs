// La Fifoutheque — inventory audit, never writes or promotes catalogue records.
import {readdirSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const clean = v => typeof v === 'string' ? v.trim() : '';
export function keys(row) {
  const out = new Set();
  if (!row || typeof row !== 'object') return [];
  const id = clean(row.id).toLowerCase();
  if (id) out.add('id:'+id);
  for (const raw of [row.source_url,row.source,row.record_url,row.notice_url]) {
    try {
      const u = new URL(clean(raw));
      if (u.protocol !== 'https:' || u.username || u.password) continue;
      const host = u.hostname.toLowerCase().replace(/^www\./,'');
      const p = u.pathname.replace(/\/+$/,'');
      const loc = host === 'loc.gov' && p.match(/^\/(?:pictures\/)?item\/(\d+)$/);
      out.add(loc ? 'id:loc-'+loc[1] : 'notice:'+host+p);
    } catch { /* Missing or non-URL fields cannot establish identity. */ }
  }
  return [...out];
}
export function audit(documents) {
  const groups = new Map(), unresolved = [], unsupported = [];
  let records = 0;
  for (const {file,data} of documents) {
    const rows = Array.isArray(data) ? data : data?.records;
    if (!Array.isArray(rows)) { unsupported.push(file); continue; }
    rows.forEach((row,index)=>{
      records++;
      const ref = {file,index,id:clean(row?.id),title:clean(row?.title_fr)||clean(row?.title_original)};
      const k = keys(row);
      if (!k.length) unresolved.push(ref);
      for (const key of k) {
        if (!groups.has(key)) groups.set(key,[]);
        groups.get(key).push(ref);
      }
    });
  }
  return {records,unsupported,unresolved,duplicateKeys:[...groups].filter(([,refs])=>refs.length>1).map(([key,refs])=>({key,refs}))};
}
function selfTest() {
  const a={id:'loc-123',source_url:'https://www.loc.gov/pictures/item/123/'};
  const b={source_url:'https://loc.gov/item/123/?x=1#x'};
  const r=audit([{file:'a',data:[a,null]},{file:'b',data:{records:[b,{id:'unique'}]}},{file:'c',data:{other:[]}}]);
  assert.equal(r.records,4);
  assert.equal(r.duplicateKeys.length,1);
  assert.equal(r.duplicateKeys[0].key,'id:loc-123');
  assert.equal(r.duplicateKeys[0].refs.length,2);
  assert.equal(r.unresolved.length,1);
  assert.deepEqual(r.unsupported,['c']);
  assert.deepEqual(keys({source_url:'https://user@loc.gov/item/123/'}),[]);
  assert.deepEqual(keys({source_url:'http://loc.gov/item/123/'}),[]);
  console.log('8 assertions OK — synthetic records only');
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if(process.argv[2]==='--test') selfTest();
  else {
    const dir=process.argv[2]||'v2/review';
    const documents=readdirSync(dir).filter(f=>f.endsWith('.json')).sort().map(file=>({file,data:JSON.parse(readFileSync(join(dir,file),'utf8'))}));
    console.log(JSON.stringify(audit(documents),null,2));
  }
}
// 2026-12-24: 8 local Node assertions passed on synthetic fixtures.
// Repeated LOC IDs observed in existing review batches (e.g. 2007676113).
// Audit is read-only; duplicate keys are signals, not a count of unique works.
// No image hash comparison or legal clearance; unsupported files are reported.
// CMA API v5 docs checked: https://openaccess-api.clevelandart.org/api/docs
// Direct CMA API retry: local DNS failure, web endpoint inaccessible.
// No browser or public test in this run; no catalogue promoted, no deployment.
