#!/usr/bin/env python3
"""La Fifoutheque : recette HTTP locale, sans publication.
python3 v2/tools/serve-demo.py --root REPERTOIRE_PREPARE
"""
import argparse
import hashlib
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

ROUTES = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/index.html': ('index.html', 'text/html; charset=utf-8'),
          '/catalogue-validated.json': ('catalogue-validated.json', 'application/json; charset=utf-8')}
PREVIEW = re.compile(r'/previews/([A-Za-z0-9_-](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9_-])?)-843\.webp\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')
MAX_PREVIEW = 5_000_000


class CatalogueIndex:
    """Index a stable catalogue snapshot; never cache the image bytes or integrity result."""
    def __init__(self):
        self.lock = Lock()
        self.key = None
        self.rows = {}

    @staticmethod
    def fingerprint(path):
        if path.is_symlink() or not path.is_file():
            return None
        s = path.stat()
        return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

    def lookup(self, path, identifier):
        with self.lock:
            try:
                before = self.fingerprint(path)
                if before is None:
                    raise ValueError('catalogue missing')
                key = (path, before)
                if key != self.key:
                    rows = json.loads(path.read_text(encoding='utf-8'))
                    if not isinstance(rows, list) or self.fingerprint(path) != before:
                        raise ValueError('unstable catalogue')
                    index = {}
                    for row in rows:
                        if not isinstance(row, dict) or not isinstance(row.get('id'), str):
                            continue
                        rid = row['id']
                        index[rid] = None if rid in index else row
                    self.rows, self.key = index, key
                return self.rows.get(identifier)
            except (OSError, ValueError):
                self.rows, self.key = {}, None
                return None


def route_for(root, request, index=None):
    path = urlsplit(request).path
    if path in ROUTES:
        return (*ROUTES[path], None)
    match = PREVIEW.fullmatch(path)
    if not match or '..' in match[1]:
        return None
    folder, catalogue = root / 'previews', root / 'catalogue-validated.json'
    if folder.is_symlink() or catalogue.is_symlink() or not catalogue.is_file():
        return None
    row = (index if index is not None else CatalogueIndex()).lookup(catalogue, match[1])
    if row is None:
        return None
    sha = row.get('local_preview_sha256')
    if (row.get('local_preview') != '.' + path or not isinstance(sha, str) or not HEX.fullmatch(sha)
        or not all(row.get(k) is True for k in
        ('title_fr_reviewed', 'rights_verified', 'dimensions_verified', 'image_verified'))):
        return None
    return path[1:], 'image/webp', sha


def handler_for(root):
    root = Path(root).resolve()
    index = CatalogueIndex()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.serve(True)

        def do_HEAD(self):
            self.serve(False)

        def serve(self, body):
            route = route_for(root, self.path, index)
            if route is None:
                self.send_error(404)
                return
            filename, mime, sha = route
            path = root / filename
            if path.is_symlink() or not path.is_file():
                self.send_error(404)
                return
            try:
                if sha is not None:
                    with path.open('rb') as f:
                        data = f.read(MAX_PREVIEW + 1)
                    if len(data) > MAX_PREVIEW or hashlib.sha256(data).hexdigest() != sha:
                        self.send_error(404)
                        return
                else:
                    data = path.read_bytes()
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Robots-Tag', 'noindex, nofollow')
            self.end_headers()
            if body:
                self.wfile.write(data)
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='v2')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    root = Path(args.root)
    if not (root / 'index.html').is_file():
        parser.error('index.html introuvable')
    with ThreadingHTTPServer(('127.0.0.1', args.port), handler_for(root)) as server:
        print(f'La Fifoutheque — http://127.0.0.1:{server.server_port}/ (local uniquement)', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()

# 2026-12-26 : index catalogue par serveur, verrouillé et invalidé par empreinte stat
# (dev/inode/taille/mtime_ns/ctime_ns). Catalogue illisible, instable ou ID dupliqué : refus.
# Intégrité SHA256 des images toujours recalculée par requête, sans cache des octets.
# Recette locale isolée de la classe exacte : 20 000 lignes synthétiques, 1 000 recherches
# concurrentes sans relecture JSON, contrôles d'invalidation, doublons, suppression,
# symlink, réécriture avec mtime restaurée et remplacement atomique réussis (0,074 s
# pour initialisation + 1 000 recherches sur ce conteneur, non contractuel).
# Intégration serveur et navigateur non retestées sur cette révision. Aucun catalogue promu.
# Politique CC0 CMA : https://www.clevelandart.org/open-access ; documentation API v5 :
# https://openaccess-api.clevelandart.org/api/docs. API groupée inaccessible via web,
# DNS local en échec. Aucun déploiement, aucune dépense, IA suspendue.
