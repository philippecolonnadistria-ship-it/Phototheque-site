"""La Fifoutheque — local derivatives; never grants rights or promotes records.
Usage: python optimize_audited.py manifest.json originals output
Manifest is a list of {id, file, sha256}; source files must be audited beforehand.
"""
import argparse, hashlib, json, re, tempfile
from pathlib import Path
from PIL import Image, ImageOps


def optimize(rows, originals, output):
    if not isinstance(rows, list):
        raise ValueError('Liste attendue')
    originals, output = Path(originals).resolve(), Path(output).resolve()
    if output == originals or output.is_relative_to(originals) or originals.is_relative_to(output):
        raise ValueError('Séparer originaux et dérivés')
    seen, report = set(), []
    for row in rows:
        ident = row['id']
        # Preserve dotted CMA accession numbers without allowing traversal or edge dots.
        if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_-](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9_-])?', ident) or '..' in ident or ident in seen:
            raise ValueError('Identifiant invalide ou dupliqué')
        seen.add(ident)
        src = (originals / row['file']).resolve()
        if not src.is_relative_to(originals) or not src.is_file():
            raise ValueError('Original absent ou hors dossier')
        with src.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest != row['sha256']:
            raise ValueError('Empreinte originale différente: ' + ident)
        with Image.open(src) as raw:
            raw.load()
            image = ImageOps.exif_transpose(raw)
            if image.mode in ('RGBA', 'LA') or 'transparency' in image.info:
                image = image.convert('RGBA')
                bg = Image.new('RGBA', image.size, 'white')
                image = Image.alpha_composite(bg, image).convert('RGB')
            else:
                image = image.convert('RGB')
            variants = []
            output.mkdir(parents=True, exist_ok=True)
            for size in (400, 843):
                im = image.copy()
                im.thumbnail((size, size), Image.Resampling.LANCZOS)
                name = f'{ident}-{size}.webp'
                target = output / name
                with tempfile.NamedTemporaryFile(dir=output, suffix='.webp', delete=False) as handle:
                    temp = Path(handle.name)
                try:
                    im.save(temp, 'WEBP', quality=84, method=6)
                    with Image.open(temp) as checked:
                        checked.load()
                        assert checked.size == im.size
                    temp.replace(target)
                finally:
                    temp.unlink(missing_ok=True)
                variants.append(dict(file=name, width=im.width, height=im.height,
                                     bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
            report.append(dict(id=ident, source_sha256=digest, variants=variants))
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest', type=Path)
    p.add_argument('originals', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    result = optimize(json.loads(args.manifest.read_text()), args.originals, args.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

# 2026-12-25: correction des identifiants CMA à points (ex. 1925.1204.1).
# 2 tests unitaires locaux du prédicat regex isolé (14 cas) réussis.
# Pas de test de bout en bout de ce module ni de recette navigateur.
# Nouvelle tentative CDN CMA locale : curl code 6 DNS. Documentation AIC
# https://api.artic.edu/docs/ et notices CMA consultables par recherche web.
# Aucun catalogue promu, aucun déploiement, IA suspendue.
