"""La Fifoutheque — audit image URLs, never auto-approve rights.
Usage: python check_images.py input.json report.json
"""
import json, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone

def check(url):
    if not isinstance(url,str) or urllib.parse.urlsplit(url).hostname != "www.artic.edu" or not url.startswith("https://www.artic.edu/iiif/2/"):
        return {"ok": False, "error": "Unsupported source"}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"La Fifoutheque catalogue audit","Range":"bytes=0-31"})
        with urllib.request.urlopen(req,timeout=15) as response:
            prefix=response.read(32)
            ok=(response.status in (200,206) and response.headers.get_content_type()=="image/jpeg" and prefix.startswith(b"\xff\xd8\xff"))
            return {"ok":ok,"status":response.status,"content_type":response.headers.get_content_type()}
    except Exception as exc:
        return {"ok":False,"error":str(exc)}

def main():
    with open(sys.argv[1],encoding="utf-8") as f:
        rows=json.load(f)
    if not isinstance(rows,list): raise ValueError("Expected catalogue array")
    report=[]
    for row in rows:
        url=row.get("image_url")
        report.append({"id":row.get("id"),"image_url":url,"checked_at":datetime.now(timezone.utc).isoformat(),**check(url)})
        time.sleep(1)
    with open(sys.argv[2],"w",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    return 0 if all(r["ok"] for r in report) and report else 1

if __name__=="__main__":
    sys.exit(main())
