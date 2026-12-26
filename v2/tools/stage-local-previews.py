"""La Fifoutheque — local-only packaging of previously validated previews.
Run stage-demo.mjs first, then: python stage-local-previews.py STAGED_DIR
DERIVATIVE_MANIFEST DERIVATIVE_DIR NEW_DIR. No network, publication or rights approval.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import tempfile
from PIL import Image

ID = re.compile(r'[A-Za-z0-9_-](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9_-])?\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_file(root, name, maximum):
    p = root / name
    if p.is_symlink() or not p.is_file() or p.stat().st_size > maximum:
        raise ValueError('Fichier absent, lié ou trop volumineux: ' + name)
    with p.open('rb') as f:
        data = f.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError('Fichier trop volumineux: ' + name)
    return data


def stage(staged, manifest, derivatives, dest, minimum=100):
    staged, derivatives, dest = map(Path, (staged, derivatives, dest))
    staged, derivatives = staged.resolve(), derivatives.resolve()
    if dest.exists() or dest.is_symlink() or not dest.parent.is_dir():
        raise ValueError('Nouveau répertoire requis')
    dest = dest.resolve()
    if any(dest.is_relative_to(p) or p.is_relative_to(dest) for p in (staged, derivatives)):
        raise ValueError('Séparer sources et destination')
    html = read_file(staged, 'index.html', 2_000_000).decode('utf-8')
    rows = json.loads(read_file(staged, 'catalogue-validated.json', 100_000_000))
    if not isinstance(rows, list) or type(minimum) is not int or minimum < 1 or len(rows) < minimum:
        raise ValueError('Palier non atteint')
    if not isinstance(manifest, list):
        raise ValueError('Manifeste attendu')
    by_id = {}
    for item in manifest:
        ident = item['id']
        if not isinstance(ident, str) or not ID.fullmatch(ident) or '..' in ident or ident in by_id:
            raise ValueError('Identifiant manifeste invalide ou dupliqué')
        by_id[ident] = item
    # The original institutional image URL remains in each record for provenance and audit.
    # Only the two display/availability reads in the staged HTML use the local preview.
    replacements = [('img.src=r.image_url', 'img.src=r.local_preview'),
                    ('await check(record.image_url,record)', 'await check(record.local_preview,record)')]
    if '<title>La Fifoutheque</title>' not in html or 'noindex,nofollow' not in html:
        raise ValueError('Identité démo absente')
    for old, new in replacements:
        if html.count(old) != 1:
            raise ValueError('Version HTML incompatible: ' + old)
        html = html.replace(old, new)
    seen, seen_source, seen_preview, total = set(), set(), set(), 0
    # Build in a temporary directory, never expose a partial catalogue on failure.
    temp = Path(tempfile.mkdtemp(prefix='.fifoutheque-', dir=dest.parent))
    try:
        (temp / 'previews').mkdir()
        for row in rows:
            ident = row['id']
            if not all(type(row.get(k)) is int and row[k] > 0 for k in ('preview_width', 'preview_height')):
                raise ValueError('Dimensions source non auditées: ' + ident)
            if ident in seen or ident not in by_id or not all(row.get(k) is True for k in ('title_fr_reviewed','rights_verified','dimensions_verified','image_verified')):
                raise ValueError('Fiche non validée ou dérivé absent: ' + ident)
            seen.add(ident)
            audit = row['image_audit']['sha256']
            item = by_id[ident]
            if not isinstance(audit, str) or not HEX.fullmatch(audit) or audit in seen_source or item['source_sha256'] != audit:
                raise ValueError('Audit source incompatible: ' + ident)
            seen_source.add(audit)
            name = ident + '-843.webp'
            variants = [v for v in item['variants'] if v.get('file') == name]
            if len(variants) != 1:
                raise ValueError('Aperçu 843 absent ou dupliqué: ' + ident)
            v = variants[0]
            data = read_file(derivatives, name, 5_000_000)
            sha = digest(data)
            if sha != v['sha256'] or sha in seen_preview or len(data) != v['bytes']:
                raise ValueError('Empreinte dérivée incompatible: ' + ident)
            seen_preview.add(sha)
            with Image.open(io.BytesIO(data)) as im:
                if im.format != 'WEBP' or im.size != (v['width'], v['height']) or not 1 <= max(im.size) <= 843:
                    raise ValueError('Format dérivé incompatible: ' + ident)
                im.load()
            (temp / 'previews' / name).write_bytes(data)
            row['local_preview'] = './previews/' + name
            row['local_preview_sha256'] = sha
            # Browser checks refer to the displayed derivative, not the larger institutional JPEG.
            row['institutional_preview_width'] = row['preview_width']
            row['institutional_preview_height'] = row['preview_height']
            row['preview_width'], row['preview_height'] = v['width'], v['height']
            total += len(data)
        (temp / 'index.html').write_text(html, encoding='utf-8')
        (temp / 'catalogue-validated.json').write_text(json.dumps(rows, ensure_ascii=False)+'\n', encoding='utf-8')
        if dest.exists() or dest.is_symlink():
            raise ValueError('Destination déjà présente')
        temp.rename(dest)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return {'records': len(rows), 'preview_bytes': total, 'files': len(rows)+2, 'publication': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('staged', type=Path)
    p.add_argument('manifest', type=Path)
    p.add_argument('derivatives', type=Path)
    p.add_argument('destination', type=Path)
    a = p.parse_args()
    print(json.dumps(stage(a.staged, json.loads(a.manifest.read_text()), a.derivatives, a.destination)))

# 2026-12-26 : corrige l’intégration avec le contrôle dimensionnel du panier actuel.
# Conserve les dimensions du JPEG institutionnel et l’audit d’origine ; la taille
# affichée et contrôlée par le navigateur correspond au WebP local dérivé.
# Aucun changement de droits, aucune publication ni modification de main/Render.
