"""Fetch candidates only; never publish unreviewed works.
Usage: python tools/fetch-aic-candidates.py candidates.json
Source: https://api.artic.edu/docs/
"""
import json, sys, time
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode

def collect(limit=100, fetch=None):
    if fetch is None:
        def fetch(url):
            with urlopen(url, timeout=30) as response:
                return json.load(response)
    rows = {}
    for page in range(1, 21):
        query = urlencode({"query[term][is_public_domain]":"true",
            "fields":"id,title,artist_title,image_id,is_public_domain,place_of_origin,dimensions,date_display",
            "limit":100,"page":page})
        result = fetch("https://api.artic.edu/api/v1/artworks/search?" + query)
        for item in result["data"]:
            if item.get("is_public_domain") is not True or not item.get("image_id") or not item.get("title"):
                continue
            key = item["id"]
            rows[key] = dict(item, title_fr=None, review_status="pending",
                source_url=f"https://www.artic.edu/artworks/{key}",
                image_url=result["config"]["iiif_url"]+"/"+item["image_id"]+"/full/843,/0/default.jpg",
                geography_status="unverified", image_status="unverified")
            if len(rows) >= limit:
                return list(rows.values())
        if not result["data"]:
            break
        time.sleep(1)
    raise RuntimeError("Insufficient candidates; no output written")

if __name__ == "__main__":
    target = Path(sys.argv[1])
    if target.exists():
        raise SystemExit("Refusing to overwrite existing file")
    target.write_text(json.dumps(collect(), ensure_ascii=False, indent=2), encoding="utf-8")
