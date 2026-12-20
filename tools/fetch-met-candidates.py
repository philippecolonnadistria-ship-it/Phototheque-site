#!/usr/bin/env python3
"""La Fifoutheque: Met candidate adapter, never publishes unreviewed records."""
import json, time, urllib.request, urllib.parse, argparse
BASE = "https://collectionapi.metmuseum.org/public/collection/"
POLICY = "https://www.metmuseum.org/hubs/open-access"
def get(path):
    with urllib.request.urlopen(BASE+path, timeout=20) as r:
        return json.load(r)
def candidate(o):
    if o.get("isPublicDomain") is not True or not o.get("primaryImageSmall") or not o.get("primaryImage") or not o.get("title"):
        return None
    return dict(id="met-"+str(o["objectID"]), title_original=o["title"], title_fr=None, artist=o.get("artistDisplayName"), source=o.get("objectURL"), rights="CC0", rights_source=POLICY, image=o["primaryImageSmall"], print_image=o["primaryImage"], geography=None, geography_evidence={k:o.get(k) for k in ("country","region","city","locale","geographyType")}, dimensions_original=o.get("dimensions"), status="pending_review")
def collect(query, count):
    out=[]; seen=set()
    for offset in range(0,10000,100):
        page=get("v1.1/search?"+urllib.parse.urlencode(dict(q=query,hasImages="true",offset=offset,limit=100)))
        ids=page.get("objectIDs") or []
        if not ids: break
        for oid in ids:
            if oid in seen: continue
            seen.add(oid)
            time.sleep(1)
            item=candidate(get("v1/objects/"+str(oid)))
            if item: out.append(item)
            if len(out)>=count: return out
    raise RuntimeError("Insufficient candidates; no catalog written")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("query"); p.add_argument("output"); p.add_argument("--count",type=int,default=100)
    a=p.parse_args()
    if not 1<=a.count<=10000: p.error("count out of range")
    records=collect(a.query,a.count)
    with open(a.output,"x",encoding="utf-8") as f: json.dump(records,f,ensure_ascii=False,indent=2)
