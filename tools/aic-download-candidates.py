"""La Fifoutheque: acquire candidate metadata only, never publish.
Usage: python tools/aic-download-candidates.py output-directory
Source: https://api.artic.edu/docs/ (2026-12-18)
"""
import json, sys, time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlencode

def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    fields = "id,title,image_id,is_public_domain,artist_title,place_of_origin,dimensions"
    seen = set()
    for page in range(1, 11):
        params = urlencode({"query[term][is_public_domain]":"true","limit":100,"page":page,"fields":fields})
        url = "https://api.artic.edu/api/v1/artworks/search?" + params
        with urlopen(Request(url, headers={"Accept":"application/json","User-Agent":"La Fifoutheque V2"}), timeout=30) as response:
            payload = json.load(response)
        for d in payload["data"]:
            i = d.get("id")
            if type(i) is not int or i <= 0 or i in seen or d.get("is_public_domain") is not True or not d.get("image_id") or not d.get("title"):
                continue
            target = out / (str(i) + ".json")
            tmp = target.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            tmp.replace(target)
            seen.add(i)
            if len(seen) == 100:
                print("100 metadata candidates; zero approved for publication")
                return
        if not payload["data"]:
            break
        time.sleep(1.1)
    raise SystemExit(f"Only {len(seen)} candidates acquired; review required")

if __name__ == "__main__":
    main()
