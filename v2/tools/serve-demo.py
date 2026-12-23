#!/usr/bin/env python3
"""La Fifoutheque: local preview, only allow the two runtime files.
Never exposes review candidates, tools, or directory listings.
Run from repository root: python3 v2/tools/serve-demo.py --root v2
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROUTES = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/index.html': ('index.html', 'text/html; charset=utf-8'),
          '/catalogue-validated.json': ('catalogue-validated.json', 'application/json; charset=utf-8')}


def handler_for(root):
    root = Path(root).resolve()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.serve(True)

        def do_HEAD(self):
            self.serve(False)

        def serve(self, body):
            route = ROUTES.get(urlsplit(self.path).path)
            if route is None:
                self.send_error(404)
                return
            filename, mime = route
            path = root / filename
            if path.is_symlink() or not path.is_file():
                self.send_error(404)
                return
            data = path.read_bytes()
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

# Recette 2026-12-23 : 8 contrôles HTTP locaux sur fixture temporaire réussis :
# accueil et index 200, catalogue absent 404, review/fichier et tools/fichier
# 404, listing review et tentative de traversée 404, catalogue présent 200
# avec en-tête X-Robots-Tag. Aucun fichier fictif dans le catalogue V2.
# Chromium : lancement et set_content minimal réussis, navigation HTTP locale
# bloquée ERR_BLOCKED_BY_ADMINISTRATOR. Pas de recette navigateur V2 ni publique.
# API AIC locale : DNS indisponible ; ouverture web API directe indisponible.
# Documentation institutionnelle : https://api.artic.edu/docs/
# Aucun catalogue promu, aucun déploiement. IA suspendue.
