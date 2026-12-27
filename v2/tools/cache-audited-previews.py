"""La Fifoutheque — conserve les JPEG exacts audités pour les dérivés locaux.
Usage: python cache-audited-previews.py candidates.json NEW_DIR
Le dossier reçoit originals/, audit.json et manifest.json compatibles avec
promote-reviewed.mjs et optimize_audited.py. Aucun droit validé ni publication.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import tempfile
import urllib.request
from PIL import Image

MAX_BYTES = 12 * 1024 * 1024
ID = re.compile(r'[A-Za-z0-9_-](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9_-])?\Z')


def acquire(rows, dest, supported, download, decode):
    if not isinstance(rows, list) or not rows:
        raise ValueError('Liste non vide requise')
    ids = set()
    for r in rows:
        key = r.get('id')
        if not isinstance(key, str) or not ID.fullmatch(key) or '..' in key or key in ids:
            raise ValueError('Identifiant invalide ou dupliqué')
        ids.add(key)
    dest = Path(dest)
    dest.mkdir()  # Never overwrite an earlier audit.
    originals = dest / 'originals'
    originals.mkdir()
    report, manifest = [], []
    for r in rows:
        key, url = r['id'], r.get('image_url')
        result = {'id': key, 'image_url': url, 'checked_at': datetime.now(timezone.utc).isoformat()}
        try:
            if not supported(url):
                raise ValueError('URL institutionnelle non prise en charge')
            raw = download(url)
            if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
                raise ValueError('Taille ou type invalide')
            info = decode(raw)
            sha = hashlib.sha256(raw).hexdigest()
            if info.get('ok') is not True or info.get('sha256') != sha or info.get('bytes') != len(raw):
                raise ValueError('Audit incohérent')
            name = sha + '.jpg'
            target = originals / name
            if not target.exists():
                with target.open('xb') as f:
                    f.write(raw)
            if target.read_bytes() != raw:
                raise ValueError('Cache incohérent')
            result.update(info)
            manifest.append({'id': key, 'file': name, 'sha256': sha})
        except Exception as exc:
            result.update(ok=False, error=str(exc))
        report.append(result)
    for name, value in [('audit.json', report), ('manifest.json', manifest)]:
        with (dest / name).open('x', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
    return report, manifest


def self_test():
    buf = io.BytesIO()
    Image.new('RGB', (32, 24), 'blue').save(buf, 'JPEG')
    raw = buf.getvalue()
    def decode(data):
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            if im.format != 'JPEG':
                raise ValueError('JPEG requis')
            return dict(ok=True, width=im.width, height=im.height,
                        bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    rows = [{'id': 'a', 'image_url': 'fixture:a'}, {'id': 'b', 'image_url': 'fixture:b'},
            {'id': 'c', 'image_url': 'invalid'}, {'id': 'd', 'image_url': 'fixture:bad'}]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'new'
        a, m = acquire(rows, p, lambda u: u.startswith('fixture:'),
                       lambda u: b'bad' if u.endswith('bad') else raw, decode)
        assert [x['ok'] for x in a] == [True, True, False, False]
        assert len(m) == 2 and m[0]['sha256'] == m[1]['sha256']
        assert len(list((p / 'originals').iterdir())) == 1
        assert (p / 'originals' / m[0]['file']).read_bytes() == raw
        assert json.loads((p / 'audit.json').read_text()) == a
        assert json.loads((p / 'manifest.json').read_text()) == m
        try:
            acquire(rows, p, None, None, None)
            raise AssertionError('Overwrite accepted')
        except FileExistsError:
            pass
        try:
            acquire([rows[0], rows[0]], p.parent / 'duplicate', None, None, None)
            raise AssertionError('Duplicate ID accepted')
        except ValueError:
            pass
        assert not (p.parent / 'duplicate').exists()
    print('8 contrôles synthétiques réussis (JPEG local, aucun réseau)')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path, nargs='?')
    p.add_argument('destination', type=Path, nargs='?')
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        self_test()
        return 0
    if not a.source or not a.destination:
        p.error('Source et destination requises')
    spec = importlib.util.spec_from_file_location('audit_preview', Path(__file__).with_name('audit-image-decode.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    def download(url):
        req = urllib.request.Request(url, headers={'User-Agent': 'La Fifoutheque preview audit'})
        with urllib.request.build_opener(module.NoRedirect()).open(req, timeout=20) as res:
            if res.status != 200 or res.headers.get_content_type() != 'image/jpeg':
                raise ValueError('HTTP ou MIME inattendu')
            return res.read(MAX_BYTES + 1)
    rows = module.records_from(json.loads(a.source.read_text(encoding='utf-8')))
    report, manifest = acquire(rows, a.destination, module.supported, download, module.decode)
    print(json.dumps({'total': len(report), 'cached': len(manifest), 'publication': False}))
    return 0 if len(report) == len(manifest) else 1


if __name__ == '__main__':
    raise SystemExit(main())
