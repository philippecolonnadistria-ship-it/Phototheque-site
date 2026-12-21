"""La Fifoutheque: offline/online preview evidence, not release approval.
CLI: python audit_previews.py candidates.json report.json
No deployment, no paid services. Pillow required. Sources: https://api.artic.edu/docs/
https://www.clevelandart.org/open-access ; https://openaccess-api.clevelandart.org/api/docs
2026-12-21: 5 local synthetic unit tests passed. Real CMA preview request failed
with temporary DNS resolution error. No local or public browser tests in this run.
"""
import argparse
import hashlib
import io
import json
import re
import time
import unittest
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

PATTERNS = (
    re.compile(r'https://www\.artic\.edu/iiif/2/[a-fA-F0-9-]+/full/(?:400|843),/0/default\.jpg'),
    re.compile(r'https://openaccess-cdn\.clevelandart\.org/([0-9]+(?:\.[0-9]+)+)/\1_web\.jpg'),
)
MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 30_000_000

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def allowed(url):
    return isinstance(url, str) and any(p.fullmatch(url) for p in PATTERNS)

def decode(data):
    if not data or len(data) > MAX_BYTES:
        raise ValueError('Invalid preview byte count')
    with Image.open(io.BytesIO(data)) as im:
        if im.format != 'JPEG' or im.width * im.height > MAX_PIXELS:
            raise ValueError('Invalid JPEG or pixel count')
        im.verify()
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        w, h = im.size
    return dict(ok=True, width=w, height=h, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

def audit(url):
    if not allowed(url):
        return dict(ok=False, error='Unsupported preview URL')
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'La Fifoutheque preview audit'})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=20) as res:
            if res.status != 200 or res.headers.get_content_type() != 'image/jpeg':
                raise ValueError('Unexpected HTTP status or MIME')
            return decode(res.read(MAX_BYTES + 1))
    except Exception as exc:
        return dict(ok=False, error=str(exc))

class Tests(unittest.TestCase):
    def test_allowed(self):
        self.assertTrue(allowed('https://openaccess-cdn.clevelandart.org/1998.78.14/1998.78.14_web.jpg'))
        self.assertTrue(allowed('https://www.artic.edu/iiif/2/abc-123/full/843,/0/default.jpg'))
    def test_reject(self):
        for url in ('https://openaccess-cdn.clevelandart.org/1998.78.14/1953.424_web.jpg', 'https://openaccess-cdn.clevelandart.org/1998.78.14/1998.78.14_print.jpg', 'https://www.artic.edu.evil.test/iiif/2/abc/full/843,/0/default.jpg', 'http://localhost/a.jpg'):
            self.assertFalse(allowed(url))
    def test_decode(self):
        b = io.BytesIO(); Image.new('RGB',(32,48)).save(b,'JPEG')
        result = decode(b.getvalue())
        self.assertEqual((result['width'],result['height']),(32,48))
        self.assertEqual(result['sha256'],hashlib.sha256(b.getvalue()).hexdigest())
    def test_invalid(self):
        for data in (b'',b'<html>not an image</html>'):
            with self.assertRaises((ValueError,OSError)): decode(data)
    def test_truncated(self):
        b = io.BytesIO(); Image.new('RGB',(32,48)).save(b,'JPEG')
        with self.assertRaises((ValueError,OSError)): decode(b.getvalue()[:-15])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidates',type=Path); p.add_argument('report',type=Path)
    args=p.parse_args()
    rows=json.loads(args.candidates.read_text(encoding='utf-8'))
    if not isinstance(rows,list) or not rows: raise ValueError('Expected nonempty array')
    ids=[r['id'] for r in rows]
    if len(set(ids))!=len(ids): raise ValueError('Duplicate IDs')
    with args.report.open('x',encoding='utf-8') as f:
        out=[]
        for row in rows:
            url=row.get('image_url')
            out.append(dict(id=row['id'], image_url=url,checked_at=datetime.now(timezone.utc).isoformat(),**audit(url)))
            time.sleep(1)
        json.dump(out,f,ensure_ascii=False,indent=2)
    return 0 if all(r['ok'] for r in out) else 1

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--self-test']: unittest.main(argv=[sys.argv[0]])
    else: sys.exit(main())
