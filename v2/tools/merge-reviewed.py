"""Merge reviewed JSON candidates and image audit evidence; no network or publication.
Usage: python merge-reviewed.py reviewed.json audit.json output.json
Audit input is an array of {id,image_url,decoded,width,height}; adapt explicitly
if the audit exporter uses a different schema. Never infer rights or geography.
"""
import json
import sys
from pathlib import Path

def merge(rows, audits):
    evidence = {}
    for a in audits:
        key = (a["id"], a["image_url"])
        if key in evidence:
            raise ValueError("Duplicate audit evidence")
        evidence[key] = a
    seen = set()
    result = []
    for r in rows:
        ident = r["id"]
        if ident in seen:
            raise ValueError("Duplicate artwork ID")
        seen.add(ident)
        a = evidence.get((ident, r.get("image_url")), {})
        if not (r.get("rights_verified") is True
                and r.get("geography_verified") is True
                and all(isinstance(r.get(k), str) and r[k].strip()
                        for k in ("title_fr", "title_original", "rights_source", "source_url"))
                and str(r.get("image_url", "")).startswith("https://")
                and a.get("decoded") is True
                and type(a.get("width")) is int and a["width"] > 0
                and type(a.get("height")) is int and a["height"] > 0):
            continue
        result.append(dict(r, image_verified=True, preview_width=a["width"], preview_height=a["height"]))
    return result

if __name__ == "__main__":
    src, audit, target = map(Path, sys.argv[1:])
    if target.exists():
        raise SystemExit("Refusing to overwrite existing output")
    rows = merge(json.loads(src.read_text()), json.loads(audit.read_text()))
    if len(rows) < 100:
        raise SystemExit(f"Only {len(rows)} approved works; no output written")
    with target.open("x", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
