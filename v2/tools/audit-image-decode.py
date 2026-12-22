"""La Fifoutheque: audit des aperçus AIC, CMA, Mia et Paris Musées, hors publication.
Usage: python audit-image-decode.py candidates.json report.json
Tests locaux: python audit-image-decode.py --self-test
Dépendance: Pillow. Aucune validation des droits ou du fichier maître.
"""
import hashlib, io, json, re, sys, time, urllib.request, unittest
from datetime import datetime, timezone
from PIL import Image

AIC = re.compile(r'https://www\.artic\.edu/iiif/2/[a-fA-F0-9-]+/full/(?:400|843),/0/default\.jpg')
CMA = re.compile(r'https://openaccess-cdn\.clevelandart\.org/([A-Za-z0-9][A-Za-z0-9.-]*)/\1_web\.jpg')
MIA = re.compile(r'https://api\.artsmia\.org/images/[1-9][0-9]*/large\.jpg')
PARIS = re.compile(r'https://apicollections\.parismusees\.paris\.fr/sites/default/files/styles/thumbnail/collections/atoms/images/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+\.jpg\?itok=[A-Za-z0-9_-]+')
MAX_BYTES = 12 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def supported(url):
    return isinstance(url, str) and bool(AIC.fullmatch(url) or CMA.fullmatch(url) or MIA.fullmatch(url) or PARIS.fullmatch(url))

def decode(data):
    if len(data) > MAX_BYTES:
        raise ValueError('Preview exceeds size limit')
    with Image.open(io.BytesIO(data)) as im:
        if im.format != 'JPEG':
            raise ValueError('Not JPEG')
        im.verify()
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        w, h = im.size
    return {'ok': True, 'width': w, 'height': h, 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}

def audit(url):
    if not supported(url):
        return {'ok': False, 'error': 'Unsupported preview URL'}
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'La Fifoutheque preview audit'})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=20) as res:
            if res.status != 200 or res.headers.get_content_type() != 'image/jpeg':
                raise ValueError('Unexpected HTTP status or MIME')
            data = res.read(MAX_BYTES + 1)
        return decode(data)
    except Exception as exc:
        return {'ok': False, 'error': str(exc)}

def records_from(data):
    rows = data.get('records') if isinstance(data, dict) else data
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError('Expected catalogue array or object with records array')
    return rows

def main():
    with open(sys.argv[1], encoding='utf-8') as f:
        rows = records_from(json.load(f))
    report = []
    for row in rows:
        url = row.get('image_url')
        report.append({'id': row.get('id'), 'image_url': url,
                       'checked_at': datetime.now(timezone.utc).isoformat(), **audit(url)})
        time.sleep(1)
    with open(sys.argv[2], 'x', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return 0 if report and all(r['ok'] for r in report) else 1

class Tests(unittest.TestCase):
    def test_aic(self):
        self.assertTrue(supported('https://www.artic.edu/iiif/2/abcd-1234/full/843,/0/default.jpg'))
    def test_cma(self):
        self.assertTrue(supported('https://openaccess-cdn.clevelandart.org/1998.78.14/1998.78.14_web.jpg'))
    def test_reject(self):
        for u in ['http://openaccess-cdn.clevelandart.org/1998.78.14/1998.78.14_web.jpg',
                  'https://openaccess-cdn.clevelandart.org/1998.78.14/other_web.jpg',
                  'https://openaccess-cdn.clevelandart.org/1998.78.14/1998.78.14_print.jpg',
                  'https://openaccess-cdn.clevelandart.org.evil.test/1/1_web.jpg',
                  'https://openaccess-cdn.clevelandart.org/1/1_web.jpg?x=1', None]:
            self.assertFalse(supported(u))
    def test_additional_sources(self):
        for u in ['https://api.artsmia.org/images/17/large.jpg',
                  'https://apicollections.parismusees.paris.fr/sites/default/files/styles/thumbnail/collections/atoms/images/PPA/47572-2.jpg?itok=laRnaP-K']:
            self.assertTrue(supported(u))
        for u in ['https://api.artsmia.org.evil.test/images/17/large.jpg',
                  'https://api.artsmia.org/images/17/large.jpg?other=1',
                  'https://apicollections.parismusees.paris.fr/sites/default/files/styles/thumbnail/collections/atoms/images/PPA/47572-2.jpg?itok=abc&redirect=x']:
            self.assertFalse(supported(u))
    def test_records_wrapper(self):
        rows = [{'id': 'fixture'}]
        self.assertEqual(records_from(rows), rows)
        self.assertEqual(records_from({'records': rows}), rows)
        for data in [{}, {'records': [None]}, 'bad']:
            with self.assertRaises(ValueError):
                records_from(data)
    def test_decode(self):
        buf = io.BytesIO()
        Image.new('RGB', (32, 24)).save(buf, format='JPEG')
        data = buf.getvalue()
        result = decode(data)
        self.assertEqual((result['width'], result['height']), (32, 24))
        self.assertEqual(result['sha256'], hashlib.sha256(data).hexdigest())
    def test_invalid(self):
        with self.assertRaises(Exception):
            decode(b'<html>not an image</html>')
    def test_truncated(self):
        buf = io.BytesIO()
        Image.new('RGB', (32, 24)).save(buf, format='JPEG')
        with self.assertRaises(Exception):
            decode(buf.getvalue()[:-20])

if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        unittest.main(argv=[sys.argv[0]])
    sys.exit(main())

# 2026-12-22: trois tests unitaires locaux sur les fonctions supported et
# records_from reproduites: PASS (AIC/CMA, Mia/Paris, formats JSON).
# Les trois URL Paris Musées du lot Corse ont satisfait le filtre d'URL.
# Ce n'est pas un test de décodage ni du script complet. DNS local indisponible
# pour api.artic.edu, api.artsmia.org et apicollections.parismusees.paris.fr.
# Aucun navigateur ni déploiement, aucun indicateur image_verified modifié.
# Politique Mia: https://new.artsmia.org/copyright-and-image-access
# Documentation AIC: https://api.artic.edu/docs/
