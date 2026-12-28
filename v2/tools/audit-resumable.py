#!/usr/bin/env python3
"""La Fifoutheque: checkpointed, sequential institutional preview audit.
Usage: python audit-resumable.py candidates.json checkpoint.json [--limit N]
No catalogue promotion. A checkpoint is tied to the exact input bytes.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path


def atomic_json(path, value):
    fd, tmp = tempfile.mkstemp(prefix='.audit-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def retry_order(identities, seen):
    """New candidates first, then oldest failed attempts, never retry successes."""
    def attempted_at(key):
        try:
            stamp = datetime.fromisoformat(seen[key]['checked_at'])
            if stamp.tzinfo is None:
                raise ValueError('missing timezone')
            return stamp.astimezone(timezone.utc)
        except (KeyError, TypeError, ValueError, OverflowError):
            return datetime.min.replace(tzinfo=timezone.utc)
    fresh = [k for k in identities if k not in seen]
    failed = [k for k in identities if k in seen and seen[k].get('ok') is not True]
    # Python's stable sort retains source order when timestamps tie.
    return fresh + sorted(failed, key=attempted_at)


def run(source, checkpoint, audit, limit, pause=time.sleep):
    if source.resolve() == checkpoint.resolve():
        raise ValueError('Checkpoint must not overwrite candidates')
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw)
    rows = data.get('records') if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ValueError('Expected nonempty candidate array')
    identities = {}
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError('Invalid candidate')
        key = r.get('id')
        url = r.get('image_url')
        if not isinstance(key, str) or not key or key in identities or not isinstance(url, str) or not url:
            raise ValueError('Missing or duplicate candidate identity')
        identities[key] = url
    state = {'candidate_sha256': digest, 'records': []}
    if checkpoint.exists():
        state = json.loads(checkpoint.read_text(encoding='utf-8'))
        if state.get('candidate_sha256') != digest or not isinstance(state.get('records'), list):
            raise ValueError('Checkpoint belongs to another input')
    seen = {}
    for r in state['records']:
        key = r.get('id')
        if key in seen or key not in identities or r.get('image_url') != identities[key]:
            raise ValueError('Checkpoint identity mismatch')
        seen[key] = r
    attempted = 0
    pending = retry_order(identities, seen)
    for key in pending:
        url = identities[key]
        if attempted >= limit:
            break
        result = audit(url)
        seen[key] = {**result, 'id': key, 'image_url': url,
                     'checked_at': datetime.now(timezone.utc).isoformat()}
        state['records'] = [seen[k] for k in identities if k in seen]
        atomic_json(checkpoint, state)
        attempted += 1
        pause(1)
    return {'attempted': attempted, 'successful': sum(r.get('ok') is True for r in seen.values()),
            'total': len(identities)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('checkpoint', type=Path)
    p.add_argument('--limit', type=int, default=25)
    a = p.parse_args()
    if not 1 <= a.limit <= 1000:
        p.error('--limit must be 1..1000')
    spec = importlib.util.spec_from_file_location('preview_audit', Path(__file__).with_name('audit-image-decode.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    summary = run(a.source, a.checkpoint, module.audit, a.limit)
    print(json.dumps(summary))
    return 0 if summary['successful'] == summary['total'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

# Journal 2026-12-28 : évite la famine des candidats en échec lors de reprises
# bornées : nouvelles notices d'abord, puis les échecs les plus anciens.
# 9 assertions Python locales sur la fonction retry_order exacte (ordre, succès
# exclus, rotation, dates invalides, fuseaux et égalités).
# SHA-256 fonction testée : e97c881ec3399490e64e81c691f632ec0fc607abaf353e96142e65a523fffd36.
# Test d'intégration du script non effectué ; catalogue réel non promu.
# CMA : https://www.clevelandart.org/open-access
# API v5 : https://openaccess-api.clevelandart.org/api/docs
# Retest API locale : erreur DNS ; API groupée inaccessible via lecteur web ;
# téléchargement direct du JPEG CMA 1940.981 en échec.
# Chromium minimal data: interrompu à 12 s (124) ; recette V2 locale/publique non effectuée.
# Aucun déploiement, aucune dépense, IA suspendue.
