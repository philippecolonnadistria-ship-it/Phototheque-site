"""Offline candidate extraction; never approves rights, translations or geography.
Usage: python prepare-aic-dump.py artworks_directory candidates.json --limit 150
Source: https://api.artic.edu/docs/ ; https://github.com/art-institute-of-chicago/api-data
"""
import argparse
import json
from pathlib import Path
from uuid import UUID

def candidate(row):
    if row.get("is_public_domain") is not True:
        return None
    ident, title = row.get("id"), row.get("title")
    if type(ident) is not int or not isinstance(title, str) or not title.strip():
        return None
    try:
        image = str(UUID(row.get("image_id") or ""))
    except (ValueError, TypeError, AttributeError):
        return None
    return {
        "id": f"aic-{ident}", "title_original": title, "title_fr": "",
        "artist": row.get("artist_title"), "date": row.get("date_display"),
        "source_url": f"https://api.artic.edu/api/v1/artworks/{ident}",
        "rights_source": "https://www.artic.edu/image-licensing",
        "institution_public_domain": True, "rights_verified": False,
        "geography_verified": False, "origin_source_text": row.get("place_of_origin"),
        "dimensions_source_text": row.get("dimensions"),
        "image_url": f"https://www.artic.edu/iiif/2/{image}/full/843,/0/default.jpg"
    }

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--limit", type=int, default=150)
    a = p.parse_args()
    if not a.directory.is_dir() or a.limit < 1:
        p.error("Existing artworks directory and positive limit required")
    rows, seen = [], set()
    for path in sorted(a.directory.glob("*.json")):
        row = candidate(json.loads(path.read_text(encoding="utf-8")))
        if row and row["id"] not in seen:
            rows.append(row)
            seen.add(row["id"])
            if len(rows) >= a.limit:
                break
    if not rows:
        raise SystemExit("No candidates; nothing written")
    with a.output.open("x", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(f"{len(rows)} candidates; none approved")

if __name__ == "__main__":
    main()
