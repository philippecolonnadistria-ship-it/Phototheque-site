"""La Fifoutheque — candidates only; never publish automatically.
Usage: python tools/aic-candidates.py extracted-artworks-dir candidates.json
Source: https://github.com/art-institute-of-chicago/api-data
"""
import json, sys
from pathlib import Path

def candidate(d):
    if d.get("is_public_domain") is not True or not d.get("image_id") or not d.get("id") or not d.get("title"):
        return None
    i = d["id"]
    return dict(institution="Art Institute of Chicago", institution_id=i,
        title_source=d["title"], title_fr=None, title_original=None,
        artist=d.get("artist_title"), creation_place=d.get("place_of_origin"),
        depicted_place=None, source_url=f"https://www.artic.edu/artworks/{i}",
        metadata_url=f"https://api.artic.edu/api/v1/artworks/{i}",
        rights_policy="https://www.artic.edu/open-access/open-access-images",
        preview_url=f"https://www.artic.edu/iiif/2/{d['image_id']}/full/843,/0/default.jpg",
        image_verified=False, commercial_rights_reviewed=False, publish=False)

def main():
    seen = {}
    for p in sorted(Path(sys.argv[1]).rglob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            c = candidate(d)
            if c: seen[c["institution_id"]] = c
        if len(seen) >= 100: break
    Path(sys.argv[2]).write_text(json.dumps(list(seen.values()), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(seen)} candidates; zero approved for publication")

if __name__ == "__main__":
    main()
