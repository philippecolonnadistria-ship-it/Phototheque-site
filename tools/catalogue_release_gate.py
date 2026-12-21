"""Offline release gate for La Fifoutheque candidate catalogue.
Usage: python tools/catalogue_release_gate.py catalogue.json audit.json
Input catalogue: array of records; audit: output of audit_local_images.py.
No network, no deployment. Human rights and translation review still required.
"""
import json
import sys

def validate(records, audit, minimum=100):
    errors = []
    images = {r["file"]: r for r in audit}
    ids, hashes = set(), set()
    if len(records) < minimum:
        errors.append(f"Catalogue: {len(records)} < {minimum}")
    for i, row in enumerate(records):
        for field in ("id", "title_fr", "title_original", "source_url",
                      "rights_url", "rights_reviewed", "image_file",
                      "geography_evidence"):
            if not row.get(field):
                errors.append(f"{i}: missing {field}")
        if row.get("rights_reviewed") is not True:
            errors.append(f"{i}: rights review not confirmed")
        key = row.get("id")
        if key in ids:
            errors.append(f"{i}: duplicate id")
        ids.add(key)
        image = images.get(row.get("image_file"), {})
        digest = image.get("sha256")
        if image.get("decoded") is not True or not digest:
            errors.append(f"{i}: image not verified")
        elif digest in hashes:
            errors.append(f"{i}: duplicate image")
        else:
            hashes.add(digest)
        if row.get("category") == "Affiches de cinéma":
            for field in ("original_width_mm", "original_height_mm", "dimensions_source_url"):
                if not row.get(field):
                    errors.append(f"{i}: missing {field}")
    return errors

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        records = json.load(f)
    with open(sys.argv[2], encoding="utf-8") as f:
        audit = json.load(f)
    errors = validate(records, audit)
    print(json.dumps({"passed": not errors, "errors": errors}, ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors))
