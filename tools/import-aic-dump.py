"""Import AIC metadata dumps locally without API pagination.
Usage: python tools/import-aic-dump.py extracted-directory candidates.json
Candidates are NOT approved for publication.
"""
import json
import sys
from pathlib import Path

def collect(directory, limit=100):
    rows = {}
    for path in sorted(Path(directory).rglob("*.json")):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeError):
            continue
        if not isinstance(item, dict):
            continue
        item = item.get("data", item)
        if not isinstance(item, dict):
            continue
        if item.get("is_public_domain") is not True:
            continue
        if not all(item.get(k) for k in ("id", "title", "image_id")):
            continue
        key = item["id"]
        rows[key] = {k: item.get(k) for k in ("id", "title", "artist_title", "image_id", "is_public_domain", "place_of_origin", "dimensions", "date_display")}
        rows[key].update(title_fr=None, review_status="pending",
            source_url=f"https://www.artic.edu/artworks/{key}",
            image_url=f"https://www.artic.edu/iiif/2/{item['image_id']}/full/843,/0/default.jpg",
            geography_status="unverified", image_status="unverified")
        if len(rows) >= limit:
            return list(rows.values())
    raise RuntimeError(f"Only {len(rows)} eligible candidates; no output written")

if __name__ == "__main__":
    target = Path(sys.argv[2])
    rows = collect(sys.argv[1], int(sys.argv[3]) if len(sys.argv) > 3 else 100)
    with target.open("x", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
