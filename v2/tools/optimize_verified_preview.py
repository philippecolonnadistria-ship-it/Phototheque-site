"""La Fifoutheque — local preview derivative; no network or publication.
Requires Pillow. Input is a local institutional JPEG already audited for SHA-256.
Usage: python optimize_verified_preview.py SOURCE AUDIT_JSON OUTPUT_WEBP
The audit must refer to the exact source bytes. Output is a new file, never overwrite.
A derivative is not a new rights approval or evidence of print resolution.

2026-12-24: local Python CLI self-test executed, 11 assertions passed on synthetic JPEGs.
No institutional bytes downloaded: local API CMA DNS resolution failed (curl 6).
Chromium headless minimal data URL did not return DOM within 15 seconds.
No V2 browser test, no public browser test, no deployment, no promotion of artworks.
Source rights policy: https://www.clevelandart.org/open-access
API 5 documentation: https://openaccess-api.clevelandart.org/api/docs
Default 843 px / quality 82 is an editorial preview choice, not a print specification.
This tool is not wired into the published catalogue; local derivatives await real source assets.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image, ImageOps

MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 40_000_000


def optimize(source, audit, output, edge=843):
    source, output = Path(source), Path(output)
    if type(edge) is not int or not 1 <= edge <= 1600:
        raise ValueError('Invalid preview edge')
    if output.suffix.lower() != '.webp':
        raise ValueError('Output must be WebP')
    if not isinstance(audit, dict) or audit.get('ok') is not True:
        raise ValueError('Successful source audit required')
    if not source.is_file() or source.stat().st_size > MAX_BYTES:
        raise ValueError('Source absent or too large')
    with source.open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    digest = hashlib.sha256(raw).hexdigest()
    if len(raw) > MAX_BYTES or audit.get('sha256') != digest or audit.get('bytes') != len(raw):
        raise ValueError('Source differs from audit')
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != 'JPEG' or im.width * im.height > MAX_PIXELS or im.size != (audit.get('width'), audit.get('height')):
            raise ValueError('Source format or dimensions differ from audit')
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        im = ImageOps.exif_transpose(im)
        im = im.convert('RGB')
        im.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        # Preserve an embedded ICC profile only when it describes RGB source data.
        opts = {'icc_profile': im.info['icc_profile']} if im.info.get('icc_profile') and Image.open(io.BytesIO(raw)).mode == 'RGB' else {}
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=82, method=6, **opts)
        size = im.size
    data = buf.getvalue()
    with Image.open(io.BytesIO(data)) as check:
        check.load()
        if check.format != 'WEBP' or check.size != size:
            raise ValueError('Derivative verification failed')
    with output.open('xb') as f:
        f.write(data)
    return {'source_sha256': digest, 'derivative_sha256': hashlib.sha256(data).hexdigest(),
            'width': size[0], 'height': size[1], 'bytes': len(data), 'format': 'WEBP',
            'purpose': 'preview-only', 'rights_approved': False, 'master_verified': False}


def self_test():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        p = Path(d)
        src = p / 'source.jpg'
        Image.new('RGB', (1200, 800), 'red').save(src, 'JPEG')
        raw = src.read_bytes()
        audit = {'ok': True, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'width': 1200, 'height': 800}
        out = p / 'preview.webp'
        r = optimize(src, audit, out)
        assert (r['width'], r['height']) == (843, 562)
        assert not r['rights_approved'] and not r['master_verified']
        assert hashlib.sha256(out.read_bytes()).hexdigest() == r['derivative_sha256']
        def reject(a, dest, edge=843):
            try:
                optimize(src, a, dest, edge)
            except (ValueError, FileExistsError):
                return True
            return False
        assert reject(audit, out)
        assert reject({**audit, 'sha256': '0'*64}, p/'bad.webp')
        assert reject({**audit, 'width': 1}, p/'bad.webp')
        assert reject({**audit, 'ok': False}, p/'bad.webp')
        assert reject(audit, p/'bad.png')
        assert reject(audit, p/'bad.webp', 0)
        assert not (p/'bad.webp').exists()
        small = p/'small.jpg'
        Image.new('RGB', (48, 32)).save(small, 'JPEG')
        b = small.read_bytes()
        a = {'ok': True, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'width': 48, 'height': 32}
        s = optimize(small, a, p/'small.webp')
        assert (s['width'], s['height']) == (48, 32)
    print('11 assertions passed (synthetic JPEGs only)')


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--self-test']:
        self_test()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('source', type=Path)
        parser.add_argument('audit', type=Path)
        parser.add_argument('output', type=Path)
        parser.add_argument('--edge', type=int, default=843)
        args = parser.parse_args()
        print(json.dumps(optimize(args.source, json.loads(args.audit.read_text(encoding='utf-8')), args.output, args.edge), indent=2))
