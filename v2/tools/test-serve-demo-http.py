#!/usr/bin/env python3
"""La Fifoutheque — local HTTP integration tests (synthetic fixtures only)."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen, Request

spec = importlib.util.spec_from_file_location('serve_demo', Path(__file__).with_name('serve-demo.py'))
server_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server_module)

class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'index.html').write_text('<h1>La Fifoutheque</h1>', encoding='utf-8')
        (self.root / 'previews').mkdir()
        self.image = self.root / 'previews' / 'test-843.webp'
        self.payload = b'synthetic fixture, not an actual WebP'
        self.image.write_bytes(self.payload)
        self.row = dict(id='test', local_preview='./previews/test-843.webp',
                        local_preview_sha256=hashlib.sha256(self.payload).hexdigest(),
                        title_fr_reviewed=True, rights_verified=True,
                        dimensions_verified=True, image_verified=True)
        self.catalogue = self.root / 'catalogue-validated.json'
        self.write_rows([self.row])
        self.server = server_module.ThreadingHTTPServer(('127.0.0.1', 0), server_module.handler_for(self.root))
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.addCleanup(self.stop_server)
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join(timeout=3)

    def write_rows(self, rows):
        self.catalogue.write_text(json.dumps(rows), encoding='utf-8')

    def request(self, path, method='GET'):
        try:
            with urlopen(Request(self.base + path, method=method), timeout=3) as r:
                return r.status, dict(r.headers), r.read()
        except HTTPError as r:
            return r.code, dict(r.headers), r.read()

    def test_allowed_routes_and_headers(self):
        status, headers, body = self.request('/')
        self.assertEqual(status, 200)
        self.assertIn(b'La Fifoutheque', body)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(headers['X-Robots-Tag'], 'noindex, nofollow')
        status, headers, body = self.request('/catalogue-validated.json')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), [self.row])

    def test_head_matches_get_without_body(self):
        path = '/previews/test-843.webp'
        status, headers, body = self.request(path)
        self.assertEqual((status, body), (200, self.payload))
        status, head, body = self.request(path, 'HEAD')
        self.assertEqual((status, body), (200, b''))
        self.assertEqual(head['Content-Length'], headers['Content-Length'])
        self.assertEqual(head['Content-Type'], 'image/webp')

    def test_changed_bytes_fail_closed(self):
        path = '/previews/test-843.webp'
        self.assertEqual(self.request(path)[0], 200)
        self.image.write_bytes(b'changed')
        self.assertEqual(self.request(path)[0], 404)
        self.assertEqual(self.request(path, 'HEAD')[0], 404)

    def test_catalogue_invalidation_and_duplicate(self):
        path = '/previews/test-843.webp'
        self.assertEqual(self.request(path)[0], 200)
        self.write_rows([self.row, self.row])
        self.assertEqual(self.request(path)[0], 404)
        self.write_rows([dict(self.row, rights_verified=False)])
        self.assertEqual(self.request(path)[0], 404)
        self.write_rows([self.row])
        self.assertEqual(self.request(path)[0], 200)
        self.catalogue.write_text('{invalid', encoding='utf-8')
        self.assertEqual(self.request(path)[0], 404)

    def test_unlisted_paths_and_symlink(self):
        (self.root / 'private.txt').write_text('fixture only', encoding='utf-8')
        for path in ['/private.txt', '/previews/../private.txt', '/previews/%2e%2e/private.txt', '/previews/unknown-843.webp']:
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 404)
        self.image.unlink()
        self.image.symlink_to(self.root / 'private.txt')
        self.assertEqual(self.request('/previews/test-843.webp')[0], 404)

if __name__ == '__main__':
    unittest.main()

# Journal 2026-12-26 : 5 tests HTTP locaux réussis en 2,601 s sur une copie
# manuelle des fonctions serveur du commit 241e472bd2dc7dac65a0b2791ca98a51479dc36e.
# Commande : python3 v2/tools/test-serve-demo-http.py
# Données synthétiques, pas de test de décodage WebP ni de navigateur.
# Chromium minimal : timeout (124) ; aucun test navigateur V2 ou public réussi.
# CMA : politique CC0 consultée https://www.clevelandart.org/open-access ;
# API groupée inaccessible via web et DNS local en échec. Aucun catalogue promu.
# Aucun déploiement, aucune dépense, IA suspendue.
