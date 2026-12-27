"""La Fifoutheque — détection locale de reproductions similaires, sans suppression.
Usage: python visual-duplicate-review.py CACHE_DIR NEW_REPORT.json
CACHE_DIR provient de cache-audited-previews.py. Pillow requis.
Les résultats sont des alertes de revue humaine, pas des preuves de droits.
"""
import argparse
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
import re
from PIL import Image, ImageOps


def signature(raw):
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != 'JPEG' or im.width * im.height > 50_000_000:
            raise ValueError('JPEG ou dimensions invalides')
        im = ImageOps.exif_transpose(im).convert('L')
        w, h = im.size
        a = im.resize((9, 8), Image.Resampling.LANCZOS)
        b = im.resize((8, 9), Image.Resampling.LANCZOS)
        bits = [a.getpixel((x,y)) > a.getpixel((x+1,y)) for y in range(8) for x in range(8)]
        bits += [b.getpixel((x,y)) > b.getpixel((x,y+1)) for y in range(8) for x in range(8)]
        value = sum(int(bit) << i for i, bit in enumerate(bits))
        return value, w / h


def scan(cache, max_checks=2_000_000, max_alerts=2000):
    cache = Path(cache)
    rows = json.loads((cache / 'manifest.json').read_text(encoding='utf-8'))
    if not isinstance(rows, list) or not rows:
        raise ValueError('Manifeste vide ou invalide')
    groups, seen_ids = defaultdict(list), set()
    for r in rows:
        ident, sha = r['id'], r['sha256']
        if not isinstance(ident, str) or not ident or ident in seen_ids:
            raise ValueError('Identifiant invalide ou dupliqué')
        if not isinstance(sha, str) or not re.fullmatch('[a-f0-9]{64}', sha) or r['file'] != sha + '.jpg':
            raise ValueError('Chemin ou empreinte invalide')
        seen_ids.add(ident)
        groups[sha].append(ident)
    # 9 blocs de 14 ou 15 bits : à distance <= 8, un bloc au moins est identique.
    buckets, known, alerts = defaultdict(list), {}, []
    checks, truncated = 0, False
    for sha, ids in sorted(groups.items()):
        p = cache / 'originals' / (sha + '.jpg')
        if p.is_symlink() or not p.is_file() or p.stat().st_size > 12*1024*1024:
            raise ValueError('JPEG absent ou invalide : ' + sha)
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError('Empreinte incohérente : ' + sha)
        sig, ratio = signature(raw)
        keys = [(i, (sig >> (14*i)) & ((1 << (16 if i == 8 else 14))-1)) for i in range(9)]
        if not truncated:
            candidates = set(other for k in keys for other in buckets[k])
            for other in sorted(candidates):
                if checks >= max_checks or len(alerts) >= max_alerts:
                    truncated = True
                    break
                checks += 1
                osig, oratio = known[other]
                distance = (sig ^ osig).bit_count()
                if distance <= 8 and max(ratio, oratio) / min(ratio, oratio) <= 1.05:
                    alerts.append({'ids_a': groups[other], 'ids_b': ids, 'distance': distance})
            for k in keys:
                buckets[k].append(sha)
            known[sha] = sig, ratio
    return {'project': 'La Fifoutheque', 'records': len(rows), 'unique_files': len(groups),
            'exact_duplicate_groups': [v for v in groups.values() if len(v)>1],
            'visual_review_pairs': alerts, 'comparisons': checks, 'truncated': truncated,
            'automatic_exclusions': 0, 'rights_validated': False, 'publication': False}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache', type=Path)
    p.add_argument('report', type=Path)
    a = p.parse_args()
    report = scan(a.cache)
    with a.report.open('x', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
