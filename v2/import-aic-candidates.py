"""Collect candidates only; never publish or assert verified rights/images.
Run locally: python3 import-aic-candidates.py
No dependencies, no credentials, no paid services.
"""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen, Request
import time

FIELDS = "id,title,artist_display,image_id,is_public_domain,place_of_origin,dimensions,date_display,copyright_notice"
def collect(limit=100):
    out = {}
    for page in range(1, 11):
        params = {"query[term][is_public_domain]":"true","fields":FIELDS,"limit":100,"page":page}
        url = "https://api.artic.edu/api/v1/artworks/search?" + urlencode(params)
        with urlopen(Request(url, headers={"User-Agent":"La Fifoutheque private catalogue research"}), timeout=30) as response:
            payload = json.load(response)
        base = payload["config"]["iiif_url"]
        if not base.startswith("https://www.artic.edu/iiif/2"):
            raise ValueError("Unexpected image endpoint")
        for r in payload["data"]:
            if r.get("is_public_domain") is not True or not r.get("image_id") or not r.get("title"):
                continue
            ident = r["id"]
            out[ident] = dict(id="aic-"+str(ident), title_original=r["title"], title_fr=None,
                artist=r.get("artist_display"), source_url="https://www.artic.edu/artworks/"+str(ident),
                metadata_url="https://api.artic.edu/api/v1/artworks/"+str(ident),
                image_url=base+"/"+r["image_id"]+"/full/843,/0/default.jpg",
                rights_source="https://www.artic.edu/terms", institution_public_domain=True,
                rights_verified=False, image_verified=False, origin_reported=r.get("place_of_origin"),
                geography_verified=False, dimensions_original=r.get("dimensions"),
                copyright_notice=r.get("copyright_notice"), date_display=r.get("date_display"))
            if len(out)>=limit:
                return list(out.values())
        time.sleep(1)
    raise RuntimeError("Insufficient candidates; no output written")

if __name__ == "__main__":
    rows = collect()
    target = Path(__file__).with_name("catalogue-candidates.json")
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    print(len(rows), "candidates; zero automatically approved")
