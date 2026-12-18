"""Verify actual downloadable JPEG previews; never infer print resolution."""
import json, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone

def verify(url):
    p = urllib.parse.urlsplit(url)
    if p.scheme != "https" or p.hostname != "www.artic.edu" or not p.path.startswith("/iiif/2/") or not p.path.endswith("/full/843,/0/default.jpg"):
        raise ValueError("Unexpected institutional preview URL")
    with urllib.request.urlopen(url, timeout=20) as response:
        if response.geturl() != url:
            raise ValueError("Redirect requires review")
        data = response.read(8 * 1024 * 1024 + 1)
        if response.headers.get_content_type() != "image/jpeg" or len(data) > 8 * 1024 * 1024 or not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
            raise ValueError("Invalid JPEG response")
        return {"bytes": len(data), "checked_at": datetime.now(timezone.utc).isoformat(), "preview_url": url, "print_resolution_verified": False}

if __name__ == "__main__":
    # Input: JSON array of preview URLs. Output: JSON lines, not a publication manifest.
    for url in dict.fromkeys(json.load(open(sys.argv[1], encoding="utf-8"))):
        try:
            print(json.dumps(verify(url)), flush=True)
        except Exception as exc:
            print(json.dumps({"preview_url": url, "error": str(exc)}), flush=True)
        time.sleep(1)
