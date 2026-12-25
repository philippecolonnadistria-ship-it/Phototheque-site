"""La Fifoutheque: evidence-only audit of institutional preview downloads.
Requires Pillow; no deployment, catalogue promotion, credentials or paid API.
Usage: python tools/audit_institutional_previews.py candidates.json audit.json --limit 100
"""
import argparse
import hashlib
import io
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from PIL import Image, ImageFile

HOSTS = {'www.artic.edu', 'openaccess-cdn.clevelandart.org'}
MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 25_000_000
ImageFile.LOAD_TRUNCATED_IMAGES = False


def allowed(url):
    if not isinstance(url, str):
        return False
    try:
        u = urlsplit(url)
        return (u.scheme == 'https' and u.hostname in HOSTS and
                u.netloc.lower() == u.hostname and not u.query and not u.fragment and
                not any(c.isspace() for c in url) and '\\' not in url and
                ((u.hostname == 'www.artic.edu' and u.path.startswith('/iiif/2/') and
                  u.path.endswith('/default.jpg')) or
                 (u.hostname == 'openaccess-cdn.clevelandart.org' and
                  u.path.lower().endswith(('_web.jpg', '_web.jpeg')))))
    except ValueError:
        return False


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError('redirect outside approved preview endpoints')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_preview(url):
    opener = build_opener(SafeRedirect())
    req = Request(url, headers={'User-Agent': 'La-Fifoutheque-preview-audit/1.0', 'Accept': 'image/jpeg'})
    with opener.open(req, timeout=15) as response:
        if response.status != 200 or not allowed(response.geturl()):
            raise ValueError('unexpected HTTP status or final URL')
        if response.headers.get_content_type() != 'image/jpeg':
            raise ValueError('unexpected content type')
        payload = response.read(MAX_BYTES + 1)
        return payload, response.geturl()


def inspect_image(payload):
    if not 0 < len(payload) <= MAX_BYTES:
        raise ValueError('empty or oversized preview')
    with Image.open(io.BytesIO(payload)) as image:
        w, h = image.size
        if image.format != 'JPEG' or min(w, h) < 128 or w * h > MAX_PIXELS:
            raise ValueError('invalid JPEG format or dimensions')
        image.verify()
    with Image.open(io.BytesIO(payload)) as image:
        image.load()
    return {'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest(),
            'preview_width': w, 'preview_height': h}


def audit(rows, limit=100, fetch=fetch_preview, sleep=time.sleep):
    ids = Counter(r.get('id') for r in rows if isinstance(r, dict) and isinstance(r.get('id'), str))
    urls = Counter(r.get('image_url') for r in rows if isinstance(r, dict) and isinstance(r.get('image_url'), str))
    results = []
    requests = 0
    for r in rows:
        if not isinstance(r, dict):
            continue
        ident, url = r.get('id'), r.get('image_url')
        result = {'id': ident, 'image_url': url, 'status': 'not_checked'}
        if not isinstance(ident, str) or not ident.strip() or ids[ident] != 1 or not allowed(url) or urls[url] != 1:
            result.update(status='rejected', reason='missing, duplicate or unapproved identity/URL')
        elif requests >= limit:
            result['reason'] = 'request limit reached'
        else:
            if requests:
                sleep(1)
            requests += 1
            result['checked_at'] = datetime.now(timezone.utc).isoformat()
            try:
                payload, final_url = fetch(url)
                if not allowed(final_url):
                    raise ValueError('unapproved final URL')
                result.update(inspect_image(payload), final_url=final_url, status='decoded')
            except Exception as exc:
                result.update(status='failed', reason=f'{type(exc).__name__}: {exc}'[:300])
        results.append(result)
    counts = Counter(r['sha256'] for r in results if r['status'] == 'decoded')
    for r in results:
        if r['status'] == 'decoded' and counts[r['sha256']] > 1:
            r.update(status='duplicate_image', reason='identical bytes across notices')
    return {'name': 'La Fifoutheque', 'status': 'evidence-only', 'requests': requests,
            'summary': dict(Counter(r['status'] for r in results)), 'results': results,
            'note': 'Successful decoding does not verify rights, artwork identity or publication readiness.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--limit', type=int, default=100)
    a = p.parse_args()
    if not 1 <= a.limit <= 1000 or a.output.name.lower() == 'catalogue-validated.json' or a.output.exists():
        p.error('new evidence file required; limit must be 1..1000')
    data = json.loads(a.input.read_text(encoding='utf-8'))
    rows = data.get('records') if isinstance(data, dict) else data
    if not isinstance(rows, list):
        p.error('expected a candidate list or records array')
    result = audit(rows, a.limit)
    with a.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(result['summary']))


if __name__ == '__main__':
    main()
