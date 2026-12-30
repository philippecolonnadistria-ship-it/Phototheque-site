"""La Fifoutheque: audit des aperçus AIC, CMA, Mia, Met, NGA et Paris Musées, hors publication.
Usage: python audit-image-decode.py candidates.json report.json
Tests locaux: python audit-image-decode.py --self-test
Dépendance: Pillow. Aucune validation des droits ou du fichier maître.
"""
import hashlib, io, json, re, sys, time, urllib.request, unittest
from datetime import datetime, timezone
from PIL import Image

AIC = re.compile(r'https://www\.artic\.edu/iiif/2/[a-fA-F0-9-]+/full/(?:400|843),/0/default\.jpg')
CMA = re.compile(r'https://openaccess-cdn\.clevelandart\.org/([A-Za-z0-9][A-Za-z0-9.-]*)/\1_web\.jpg')
# Narrow allowlist for the exact 640px institutional notice proxy; no arbitrary target.
CMA_PROXY = re.compile(r'https://www\.clevelandart\.org/_next/image\?q=75&url=https%3A%2F%2Fpiction\.clevelandart\.org%2Fcma%2Fump\.di%3Fe%3D[0-9A-Fa-f]{32,128}%26s%3D[0-9]{1,12}%26se%3D[0-9]{1,12}%26v%3D[0-9]{1,6}%26f%3D[0-9]{4}\.[0-9]+(?:\.[0-9]+)*_o[0-9]+\.jpg&w=640')
MIA = re.compile(r'https://api\.artsmia\.org/images/[1-9][0-9]*/large\.jpg')
PARIS = re.compile(r'https://apicollections\.parismusees\.paris\.fr/sites/default/files/styles/thumbnail/collections/atoms/images/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+\.jpg\?itok=[A-Za-z0-9_-]+')
MET_IIIF = re.compile(r'https://collectionapi\.metmuseum\.org/api/collection/v1/iiif/[1-9][0-9]*/[1-9][0-9]*/main-image')
MET_CDN = re.compile(r'https://images\.metmuseum\.org/CRDImages/[a-z]{2}/(?:original|web-large)/[A-Za-z0-9][A-Za-z0-9_.-]*\.jpg')
PARIS_NOTICE = re.compile(r'https://www\.parismuseescollections\.paris\.fr/sites/default/files/styles/pm_notice/public/atoms/images/[A-Za-z0-9_-]+/[A-Za-z0-9][A-Za-z0-9_.-]*\.jpg\?itok=[A-Za-z0-9_-]+')
LOC_CPH = re.compile(r'https://cdn\.loc\.gov/service/pnp/cph/([0-9][a-z])([0-9]{5})/\1([0-9]{5})/\1([0-9]{5})/\1([0-9]{5})[rv]\.jpg')
NGA = re.compile(r'https://api\.nga\.gov/iiif/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}/full/!800,800/0/default\.jpg')
MAX_BYTES = 12 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def loc_supported(url):
    m = LOC_CPH.fullmatch(url)
    if not m:
        return False
    return all(x.endswith('00') and int(x) <= int(m[5]) for x in m.group(2, 3, 4)) and int(m[5]) - int(m[4]) < 100

def supported(url):
    return isinstance(url, str) and bool(AIC.fullmatch(url) or CMA.fullmatch(url) or CMA_PROXY.fullmatch(url) or MIA.fullmatch(url) or PARIS.fullmatch(url) or MET_IIIF.fullmatch(url) or MET_CDN.fullmatch(url) or PARIS_NOTICE.fullmatch(url) or NGA.fullmatch(url) or loc_supported(url))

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
    # Un rapport par lot, avec reprise explicite dans un nouveau fichier.
    # Les succès antérieurs sont conservés sans changer leur date de contrôle.
    import argparse
    parser = argparse.ArgumentParser(description='Audit des aperçus institutionnels')
    parser.add_argument('candidates')
    parser.add_argument('output')
    parser.add_argument('--resume', help='Rapport précédent, explicitement choisi')
    parser.add_argument('--limit', type=int, help='Nombre maximal de nouveaux téléchargements')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('--limit doit être positif')
    with open(args.candidates, encoding='utf-8') as f:
        rows = records_from(json.load(f))
    previous = []
    if args.resume:
        with open(args.resume, encoding='utf-8') as f:
            previous = records_from(json.load(f))
    report = []
    # Aucun fichier existant écrasé, y compris si output == resume.
    with open(args.output, 'x', encoding='utf-8') as f:
        pending = audit_batch(rows, previous, args.limit, report, audit, time.sleep)
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f'{len(report)} contrôles enregistrés ; {pending} restant à traiter.')
    return 0 if report and not pending and all(r['ok'] for r in report) else 1

def audit_batch(rows, previous, limit, report, check, pause):
    """Réutilise seulement les succès complets du rapport local choisi, par ID + URL exacte.
    Les erreurs sont retentées ; aucune date de contrôle ni preuve n'est inventée.
    """
    identities = [(r.get('id'), r.get('image_url')) for r in rows]
    if any(not isinstance(i, str) or not i.strip() or not isinstance(u, str)
           for i, u in identities) or len({i for i, u in identities}) != len(identities):
        raise ValueError('Identifiants candidats absents ou dupliqués')
    cache = {}
    seen = set()
    for a in previous:
        i, u = a.get('id'), a.get('image_url')
        if not isinstance(i, str) or not isinstance(u, str):
            raise ValueError('Identité du rapport invalide')
        key = (i, u)
        if key in seen:
            raise ValueError('Preuve dupliquée dans le rapport précédent')
        seen.add(key)
        try:
            stamp = datetime.fromisoformat(a.get('checked_at', ''))
            valid_time = stamp.utcoffset() is not None and stamp <= datetime.now(timezone.utc)
        except (ValueError, TypeError):
            valid_time = False
        if (supported(u) and a.get('ok') is True and valid_time
                and all(type(a.get(k)) is int and a[k] > 0 for k in ('width', 'height', 'bytes'))
                and a['bytes'] <= MAX_BYTES and isinstance(a.get('sha256'), str)
                and re.fullmatch(r'[0-9a-fA-F]{64}', a['sha256'])):
            cache[key] = a
    attempted = pending = 0
    for i, u in identities:
        key = (i, u)
        if key in cache:
            report.append(cache[key].copy())
        elif limit is not None and attempted >= limit:
            pending += 1
        else:
            report.append({'id': i, 'image_url': u,
                           'checked_at': datetime.now(timezone.utc).isoformat(), **check(u)})
            attempted += 1
            pause(1)
    return pending

class Tests(unittest.TestCase):
    def test_batch_resume(self):
        u = 'https://www.artic.edu/iiif/2/abcd-1234/full/843,/0/default.jpg'
        v = u.replace('abcd-1234', 'abcd-1235')
        rows = [{'id': 'a', 'image_url': u}, {'id': 'b', 'image_url': v}]
        success = {'id': 'a', 'image_url': u, 'ok': True, 'width': 843,
                   'height': 500, 'bytes': 5000, 'sha256': 'a' * 64,
                   'checked_at': '2026-01-01T00:00:00+00:00'}
        calls = []
        def check(url):
            calls.append(url)
            return {'ok': False, 'error': 'synthetic'}
        report = []
        self.assertEqual(audit_batch(rows, [success], 1, report, check, lambda n: None), 0)
        self.assertEqual(calls, [v])
        self.assertEqual(report[0], success)
        self.assertFalse(report[1]['ok'])
        calls.clear()
        report = []
        self.assertEqual(audit_batch(rows, [], 1, report, check, lambda n: None), 1)
        self.assertEqual(calls, [u])
        calls.clear()
        report = []
        self.assertEqual(audit_batch(rows, [{**success, 'image_url': v}], 1, report, check, lambda n: None), 1)
        self.assertEqual(calls, [u])
        calls.clear()
        report = []
        self.assertEqual(audit_batch(rows, [{**success, 'sha256': 'bad'}], 1, report, check, lambda n: None), 1)
        self.assertEqual(calls, [u])
        with self.assertRaises(ValueError):
            audit_batch(rows, [success, success], 1, [], check, lambda n: None)
        with self.assertRaises(ValueError):
            audit_batch([rows[0], rows[0]], [], 1, [], check, lambda n: None)

    def test_loc_cph(self):
        root = 'https://cdn.loc.gov/service/pnp/cph/3g00000/3g09000/3g09000/'
        for suffix in ['3g09015v.jpg', '3g09015r.jpg']:
            self.assertTrue(supported(root + suffix))
        for url in [root + '3g09015_150px.jpg', root + '3g09015u.tif',
                    root + '3g09115v.jpg', root + '3g09015v.jpg?x=1',
                    root + '4g09015v.jpg',
                    root.replace('cdn.loc.gov', 'cdn.loc.gov.evil.test') + '3g09015v.jpg']:
            self.assertFalse(supported(url))

    def test_nga(self):
        base = 'https://api.nga.gov/iiif/'
        suffix = '/full/!800,800/0/default.jpg'
        ids = ['0b9cefb5-1ee4-401a-8154-8d4039191a28',
               '54ee6643-e0f9-4b92-a1d2-441e5108724d',
               '99758d9d-c10b-4d02-a198-7e49afb1f3a6',
               '57b84473-f6f3-4bab-ad88-344bb4d56fb7']
        valid = [base + i + suffix for i in ids]
        sample = valid[0]
        invalid = [sample.replace('https:', 'http:'),
                   sample.replace('api.nga.gov', 'api.nga.gov.evil.test'),
                   sample + '?x=1', sample.replace('!800,800', 'full'),
                   sample.replace('!800,800', '!8000,8000'),
                   sample.replace('/full/', '/../'),
                   sample.replace(ids[0], 'abcd-1234'),
                   sample.replace('default.jpg', 'default.png')]
        for url in valid:
            self.assertTrue(supported(url), url)
        for url in invalid:
            self.assertFalse(supported(url), url)

    def test_aic(self):
        self.assertTrue(supported('https://www.artic.edu/iiif/2/abcd-1234/full/843,/0/default.jpg'))
    def test_cma(self):
        self.assertTrue(supported('https://openaccess-cdn.clevelandart.org/1998.78.14/1998.78.14_web.jpg'))
    def test_cma_notice_proxy(self):
        base = 'https://www.clevelandart.org/_next/image?q=75&url=https%3A%2F%2Fpiction.clevelandart.org%2Fcma%2Fump.di%3Fe%3D'
        a = base + '3ADD11EFAEA511BECFBAB68FD8CEFF9C09AFF6A4665B0BFBB929F6285FBE718A%26s%3D24247294%26se%3D399313166%26v%3D5%26f%3D1993.9_o5.jpg&w=640'
        b = base + '17919EA123D5A305A7A861A8FD28C954C4F26963337057AF7EED460C6FACE206%26s%3D24247294%26se%3D116628280%26v%3D3%26f%3D1934.340_o5.jpg&w=640'
        for u in [a, b]:
            self.assertTrue(supported(u), u)
        for u in [a.replace('www.clevelandart.org','www.clevelandart.org.evil.test'),
                  a.replace('piction.clevelandart.org','piction.clevelandart.org.evil.test'),
                  a.replace('https%3A','http%3A'), a.replace('ump.di','redirect'),
                  a+'&x=1', a.replace('w=640','w=99999'),
                  a.replace('1993.9_o5.jpg','..%2Ftest.jpg'),
                  a.replace('%26s%3D','%26redirect%3D'),
                  a.replace('q=75','q=100'), a.replace('o5.jpg','o5.png')]:
            self.assertFalse(supported(u), u)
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
    def test_met_and_paris_notice(self):
        valid = [
            'https://collectionapi.metmuseum.org/api/collection/v1/iiif/415970/776523/main-image',
            'https://collectionapi.metmuseum.org/api/collection/v1/iiif/16083/12034/main-image',
            'https://collectionapi.metmuseum.org/api/collection/v1/iiif/812230/1831421/main-image',
            'https://images.metmuseum.org/CRDImages/ad/original/264999.jpg',
            'https://www.parismuseescollections.paris.fr/sites/default/files/styles/pm_notice/public/atoms/images/PPA/47572-2.jpg?itok=wYalea9M',
            'https://www.parismuseescollections.paris.fr/sites/default/files/styles/pm_notice/public/atoms/images/PPA/aze_ppd05650_008.jpg?itok=EgVHOZqu',
            'https://www.parismuseescollections.paris.fr/sites/default/files/styles/pm_notice/public/atoms/images/PPA/aze_ppd05665_011.jpg?itok=WJdSpC28'
        ]
        invalid = [valid[0].replace('https:', 'http:'),valid[0].replace('.org/', '.org.evil.test/'),
                   valid[0]+'?x=1',valid[0].replace('/415970/', '/0/'),valid[3].replace('/ad/', '/../'),
                   valid[3].replace('/original/','/original/../'),valid[4]+'&redirect=x',
                   valid[4].replace('.fr/', '.fr.evil.test/'),valid[4].replace('47572-2.jpg', '../47572-2.jpg'),None]
        for u in valid:
            self.assertTrue(supported(u), u)
        for u in invalid:
            self.assertFalse(supported(u), u)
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

# 2026-12-27 : élargit le filtre de transport à sept URL existantes des candidats Corse
# (Met IIIF/CDN et Paris Musées pm_notice), auparavant rejetées avant tout téléchargement.
# 17 assertions Python locales sur les trois nouvelles expressions exactes (7 URL réelles,
# 10 variantes refusées). Test du script complet non exécuté. Les contrôles JPEG,
# taille, SHA-256 et absence de redirection restent inchangés. Aucun droit déduit de l'URL.
# Politique Met : https://www.metmuseum.org/policies/image-resources
# CMA : https://www.clevelandart.org/open-access ; documentation API v5 consultée.
# DNS local CMA, Met et Paris Musées : curl 6 ; aucun nouvel actif décodé.
# Chromium minimal data: interrompu après 12 s (124), aucun test navigateur V2/public.
# Aucun catalogue promu, aucun déploiement, IA suspendue.

# 2026-12-29 : URL LOC CPH, JPEG r/v, dérivée d'une notice officielle :
# https://www.loc.gov/pictures/item/2001700143/ . 8 assertions Python locales
# sur la nouvelle expression et sa fonction de contrôle (pas la suite entière).
# Téléchargement CDN : DNS indisponible. Aucun décodage réel, ni validation
# des droits, ni recette navigateur V2. Pas de publication ni de dépense.

# 2026-12-29 23h10 : deux aperçus de notices CMA (1993.9, 1934.340)
# entraient en revue mais étaient refusés par le filtre de transport. Autorise
# uniquement la forme institutionnelle 640 px observée, cible Piction fixe,
# paramètres stricts. Pas d'autorisation de redirection ni de fichier print.
# 12 assertions locales Python sur l'expression exacte (2 URL de notices, 10
# variantes invalides) réussies ; suite intégrale et transport non testés.
# Notices https://www.clevelandart.org/art/1993.9 et
# https://www.clevelandart.org/art/1934.340 ; droits CC0 :
# https://www.clevelandart.org/open-access ; API v5 :
# https://openaccess-api.clevelandart.org/api/docs . API et CDN en échec DNS
# local (curl 6). Chromium minimal data: interrompu après 10 s (124),
# pas de recette navigateur V2 ou publique. Aucun décodage institutionnel,
# aucune promotion, aucun déploiement. IA suspendue. Si le proxy renvoie
# autre chose que JPEG, le rejet MIME/décodage actuel reste obligatoire.

# 2026-12-30 : support des quatre URL d'aperçus NGA institutionnels 800 px
# consultées et affichées dans le lecteur web (voir review/nga-open-access-2026-12-30.json).
# 12/12 assertions Python locales sur l'expression NGA exacte (4 URL, 8 variantes).
# Suite complète et téléchargement non testés : DNS local api.nga.gov indisponible.
# Les droits CC0 sont documentés par les notices et https://www.nga.gov/terms-and-notices .
# Aucun image_verified activé ; décodage et hash requis avant promotion.
# Aucune recette navigateur V2, aucune publication ni dépense. IA suspendue.

# 2026-12-30 11h10 : audit par lots bornés (--limit), reprise explicite
# (--resume) par ID + URL, date d'origine préservée, erreurs retentées,
# sortie nouvelle obligatoire. Tests de reprise ajoutés, suite Python non
# exécutée dans cette modification. Aucun audit institutionnel réalisé :
# DNS AIC curl 6, API directe et politique image non accessibles par web ;
# documentation https://api.artic.edu/docs/ accessible. Chromium minimal
# interrompu après 12 s (124). Aucun test V2/public, aucune promotion,
# aucun déploiement, aucune dépense. IA suspendue.
