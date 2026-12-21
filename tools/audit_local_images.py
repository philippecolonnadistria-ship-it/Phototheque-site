"""Audit downloaded JPEGs without network or publication.
Run: python tools/audit_local_images.py DIRECTORY
Outputs JSON evidence; exits nonzero if empty or any image fails.
"""
import hashlib
import json
import sys
from pathlib import Path
from verify_image_decode import verify

def audit(root):
    results = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg"}:
            continue
        row = {"file": path.relative_to(root).as_posix()}
        try:
            data = path.read_bytes()
            row.update(verify(data))
            row["sha256"] = hashlib.sha256(data).hexdigest()
        except Exception as exc:
            row.update(decoded=False, error=str(exc))
        results.append(row)
    return results

if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        raise SystemExit("Usage: audit_local_images.py DIRECTORY")
    rows = audit(Path(sys.argv[1]))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    raise SystemExit(0 if rows and all(r["decoded"] for r in rows) else 1)
