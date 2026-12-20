"""Audit candidate IIIF URLs without publishing or modifying the catalogue.
Input: JSON array of objects containing image_url. Output: JSON audit.
"""
import json, sys, time, urllib.request, urllib.parse
def audit(url):
    p = urllib.parse.urlparse(url)
    if p.scheme != "https" or p.hostname != "www.artic.edu" or not p.path.startswith("/iiif/2/"):
        return {"ok": False, "error": "Unexpected IIIF URL"}
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            mime = r.headers.get_content_type()
            data = r.read(10000001)
            ok = mime == "image/jpeg" and data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9") and len(data) <= 10000000
            return {"ok": ok, "mime": mime, "bytes": len(data)}
    except Exception as e:
        return {"ok": False, "error": str(e)}
def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = json.load(f)
    results = []
    for row in rows:
        url = row.get("image_url", "")
        results.append({"id": row.get("id"), "url": url, **audit(url)})
        time.sleep(1)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    return int(not all(r["ok"] for r in results) or not results)
if __name__ == "__main__":
    sys.exit(main())
