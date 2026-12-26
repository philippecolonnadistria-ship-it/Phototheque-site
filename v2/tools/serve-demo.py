#!/usr/bin/env python3
"""La Fifoutheque : recette HTTP locale, sans publication.
python3 v2/tools/serve-demo.py --root REPERTOIRE_PREPARE
"""
import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROUTES = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/index.html': ('index.html', 'text/html; charset=utf-8'),
          '/catalogue-validated.json': ('catalogue-validated.json', 'application/json; charset=utf-8')}
PREVIEW = re.compile(r'/previews/([A-Za-z0-9_-](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9_-])?)-843\.webp\Z')


def route_for(root, request):
    path = urlsplit(request).path
    if path in ROUTES:
        return ROUTES[path]
    match = PREVIEW.fullmatch(path)
    if not match or '..' in match[1]:
        return None
    folder, catalogue = root / 'previews', root / 'catalogue-validated.json'
    if folder.is_symlink() or catalogue.is_symlink() or not catalogue.is_file():
        return None
    try:
        rows = json.loads(catalogue.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(rows, list) or not any(isinstance(r, dict) and r.get('id') == match[1]
        and r.get('local_preview') == '.' + path and all(r.get(k) is True for k in
        ('title_fr_reviewed', 'rights_verified', 'dimensions_verified', 'image_verified')) for r in rows):
        return None
    return path[1:], 'image/webp'


def handler_for(root):
    root = Path(root).resolve()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.serve(True)

        def do_HEAD(self):
            self.serve(False)

        def serve(self, body):
            route = route_for(root, self.path)
            if route is None:
                self.send_error(404)
                return
            filename, mime = route
            path = root / filename
            if path.is_symlink() or not path.is_file():
                self.send_error(404)
                return
            try:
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
