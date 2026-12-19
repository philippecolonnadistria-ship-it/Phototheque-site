"""La Fifoutheque: full preview decoding, not rights or print approval.
Usage: python audit-image-decode.py candidates.json report.json
Requires Pillow (local dependency only). No automatic publication.
"""
import io, json, re, sys, time, urllib.request
from datetime import datetime, timezone
from PIL import Image

PATTERN = re.compile(r"https://www\.artic\.edu/iiif/2/[a-fA-F0-9-]+/full/843,/0/default\.jpg")
MAX_BYTES = 12 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def audit(url):
    if not isinstance(url, str) or not PATTERN.fullmatch(url):
        return {"ok": False, "error": "Unsupported preview URL"}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "La Fifoutheque preview audit"})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=20) as res:
            if res.status != 200 or res.headers.get_content_type() != "image/jpeg":
                raise ValueError("Unexpected HTTP status or MIME")
            data = res.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Preview exceeds size limit")
        with Image.open(io.BytesIO(data)) as im:
            if im.format != "JPEG":
                raise ValueError("Not JPEG")
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            w, h = im.size
        return {"ok": True, "width": w, "height": h, "bytes": len(data)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = json.load(f)
    if not isinstance(rows, list):
        raise ValueError("Expected catalogue array")
    report = []
    for row in rows:
        url = row.get("image_url")
        report.append({"id": row.get("id"), "image_url": url,
                       "checked_at": datetime.now(timezone.utc).isoformat(), **audit(url)})
        time.sleep(1)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return 0 if report and all(r["ok"] for r in report) else 1

if __name__ == "__main__":
    sys.exit(main())
