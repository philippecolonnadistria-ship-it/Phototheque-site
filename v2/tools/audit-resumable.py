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
    pending = [k for k in identities if k not in seen]
    pending += [k for k in identities if k in seen and seen[k].get('ok') is not True]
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
