"""Export candidate metadata for manual French title, rights and geography review.
Run: python3 tools/export-review.py from v2. No network or dependencies.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("id", "title_original", "title_fr", "artist", "source_url",
          "metadata_url", "image_url", "rights_source", "copyright_notice",
          "origin_reported", "dimensions_original", "date_display",
          "rights_verified", "image_verified", "geography_verified",
          "review_notes")

def export(rows, stream):
    writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore", delimiter=";")
    writer.writeheader()
    seen = set()
    for row in rows:
        ident = row.get("id")
        if not ident or ident in seen:
            raise ValueError("Missing or duplicate identifier")
        seen.add(ident)
        clean = {}
        for key in FIELDS:
            value = row.get(key, "")
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            clean[key] = value
        writer.writerow(clean)

if __name__ == "__main__":
    rows = json.loads((ROOT / "catalogue-candidates.json").read_text(encoding="utf-8"))
    target = ROOT / "catalogue-review.csv"
    temporary = target.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as stream:
        export(rows, stream)
    temporary.replace(target)
    print(f"{len(rows)} candidates exported; no approval changed")
