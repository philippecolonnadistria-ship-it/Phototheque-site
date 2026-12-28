#!/usr/bin/env python3
"""La Fifoutheque: export the conflict-free inventory into a fresh audit queue.
Usage: python3 prepare-audit-queue.py NEW_QUEUE.json REVIEW1.json REVIEW2.json ...
Run next: audit-image-decode.py with the resulting queue, then promote-reviewed.mjs.
No network, no approval, no publication. Source records are never edited.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

SAFE = re.compile(r'[A-Za-z0-9_-](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9_-])?\Z')


def audit_id(source_id):
    if not isinstance(source_id, str) or not source_id or source_id.strip() != source_id:
        raise ValueError('Invalid source ID')
    if SAFE.fullmatch(source_id) and '..' not in source_id:
        return source_id
    return 'ref-' + hashlib.sha256(source_id.encode('utf-8')).hexdigest()


def prepare(inventory, batches):
    rows, seen = [], set()
    for item in inventory['readyForImageAudit']:
        raw = batches[item['file']]
        if isinstance(raw, dict):
            raw = next((raw[k] for k in ('records', 'candidates', 'rows') if raw.get(k) is not None), None)
        idx = item['index']
        if not isinstance(raw, list) or type(idx) is not int or not 0 <= idx < len(raw):
            raise ValueError('Inventory index mismatch')
        record = raw[idx]
        if any(record.get(k) != item.get(k) for k in ('id', 'source_url', 'image_url', 'title_fr')):
            raise ValueError('Inventory record mismatch')
        if not all(record.get(k) is True for k in ('rights_verified', 'dimensions_verified', 'title_fr_reviewed')):
            raise ValueError('Documentary review missing')
        ident = audit_id(record['id'])
        if ident in seen:
            raise ValueError('Duplicate or colliding audit ID')
        seen.add(ident)
        copy = dict(record, id=ident, institutional_record_id=record['id'], image_verified=False)
        for k in ('image_audit', 'preview_width', 'preview_height', 'local_preview', 'local_preview_sha256'):
            copy.pop(k, None)
        rows.append(copy)
    return rows


def self_test():
    r = dict(id='parismusees:PPD3577', source_url='https://museum.example/1',
             image_url='https://museum.example/1.jpg', title_fr='Ajaccio', rights_verified=True,
             dimensions_verified=True, title_fr_reviewed=True, image_verified=True, image_audit={'old': True})
    i = dict(file='a', index=0, **{k:r[k] for k in ('id','source_url','image_url','title_fr')})
    inv = {'readyForImageAudit':[i]}
    q = prepare(inv, {'a':{'records':[r]}})[0]
    assert SAFE.fullmatch(q['id']) and q['id'] == audit_id(r['id'])
    assert q['institutional_record_id'] == r['id'] and r['image_verified'] is True
    assert q['image_verified'] is False and 'image_audit' not in q
    assert audit_id('1925.1204.1') == '1925.1204.1'
    assert audit_id('../x') != audit_id('x') and '..' not in audit_id('../x')
    assert prepare({'readyForImageAudit':[]}, {'a':[r]}) == []
    for bad_inv, bad_batches in [(inv, {'a':[dict(r, image_url='changed')]}),
                                  (inv, {'a':[dict(r, rights_verified=False)]}),
                                  ({'readyForImageAudit':[i,i]}, {'a':[r]})]:
        try:
            prepare(bad_inv, bad_batches)
        except ValueError:
            continue
        raise AssertionError('Expected rejection')
    print('9 synthetic checks passed; no artwork promoted')


def main():
    if sys.argv[1:] == ['--self-test']:
        self_test()
        return
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    out, *paths = sys.argv[1:]
    if len(set(paths)) != len(paths):
        raise ValueError('Duplicate source file')
    before = {p:Path(p).read_bytes() for p in paths}
    inventory = json.loads(subprocess.check_output(['node', str(Path(__file__).with_name('review-identity-inventory.mjs')), *paths]))
    if any(Path(p).read_bytes() != data for p,data in before.items()):
        raise ValueError('Source file changed during inventory')
    queue = prepare(inventory, {p:json.loads(data) for p,data in before.items()})
    with Path(out).open('x', encoding='utf-8') as f:
        json.dump(queue, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'{len(queue)} candidates for fresh image audit; zero approvals added')


if __name__ == '__main__':
    main()
