#!/usr/bin/env python3
"""La Fifoutheque: prepare local WebP previews from previously audited source files.

Usage: python3 optimize-previews.py validated.json audited-images staging
Source files are named by their audited SHA-256, with no extension.
The staging directory must not exist. Never writes to the live catalogue.
Requires Pillow with WebP support. No network, no automatic publication.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
from PIL import Image


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(record, source_dir, asset_dir):
    audit = record.get('image_audit') or {}
    sha = audit.get('sha256', '')
    if not (record.get('image_verified') is True and record.get('rights_verified') is True
            and record.get('title_fr_reviewed') is True and record.get('dimensions_verified') is True
            and isinstance(sha, str) and re.fullmatch(r'[0-9a-fA-F]{64}', sha)):
        raise ValueError('Notice non vérifiée')
    sha = sha.lower()
    data = (source_dir / sha).read_bytes()
    if len(data) != audit.get('bytes') or digest(data) != sha:
        raise ValueError('Octets source différents de l’audit')
    with Image.open(io.BytesIO(data)) as original:
        original.load()
        if original.size != (record.get('preview_width'), record.get('preview_height')):
            raise ValueError('Dimensions source différentes de l’audit')
        if getattr(original, 'n_frames', 1) != 1 or original.getexif().get(274, 1) != 1:
            raise ValueError('Animation ou orientation EXIF à examiner')
        im = original.convert('RGB') if original.mode not in ('RGBA', 'LA') and 'transparency' not in original.info else original.convert('RGBA')
        im.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
        width, height = im.size
        # Preview only: no metadata is intentionally copied; never use for print.
        result = io.BytesIO()
        im.save(result, format='WEBP', quality=82, method=6)
        binary = result.getvalue()
    with Image.open(io.BytesIO(binary)) as check:
        check.load()
        if check.format != 'WEBP' or check.size != (width, height):
            raise ValueError('Aperçu produit non décodable')
    out_sha = digest(binary)
    name = out_sha + '.webp'
    (asset_dir / name).write_bytes(binary)
    return {**record, 'optimized_preview': {'path': 'assets/previews/' + name,
            'sha256': out_sha, 'source_sha256': sha, 'bytes': len(binary),
            'width': width, 'height': height}}


def build(input_file, source_dir, destination):
    records = json.loads(input_file.read_text(encoding='utf-8'))
    if not isinstance(records, list) or not records:
        raise ValueError('Le catalogue doit être une liste non vide')
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Assemble the full batch outside the target, then publish staging atomically.
    with tempfile.TemporaryDirectory(prefix='.fifoutheque-', dir=destination.parent) as temp:
        staging = Path(temp) / 'staging'
        asset_dir = staging / 'assets' / 'previews'
        asset_dir.mkdir(parents=True)
        output = [prepare(r, source_dir, asset_dir) for r in records]
        (staging / 'catalogue-optimized-review.json').write_text(
            json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        if destination.exists():
            raise FileExistsError(destination)
        staging.rename(destination)
    return len(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('input_file', 'source_dir', 'destination'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    print(f'{build(args.input_file, args.source_dir, args.destination)} aperçus préparés pour revue ; aucune publication.')
