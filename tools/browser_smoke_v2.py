"""Local Chromium smoke test. Synthetic fixtures intercepted in memory only.
Run: python tools/browser_smoke_v2.py (requires Playwright and Chromium).
Set CHROMIUM_SINGLE_PROCESS=1 only in a restricted local test sandbox.
Set FIFOUTHEQUE_DOM_ONLY=1 for the simulated DOM test (no HTTP navigation).
This does not validate any real artwork, rights, image or public deployment.

2026-12-23: Chromium 144.0.7559.96, DOM-only mode: PASS threshold 100,
PASS 1440px and 390px (pagination, filters, search, rights exclusion,
original format, price, cart reload, fake order, broken image).
Tested HTML blob 9b88601063e5619a3108ce14fd380912deb48f44, copied locally
excluding trailing journal comments; executable prefix matched 13764
UTF-16 code units and FNV-1a 665812933. Mocked fetch, images and storage.
HTTP-local mode: ERR_BLOCKED_BY_ADMINISTRATOR at 127.0.0.1 before assertions.
AIC API local DNS failed again; https://api.artic.edu/docs/ accessible by
web search. No real catalogue validation, no public browser test, no
deployment, no new unit-test claim. IA suspended.

2026-12-25: updated obsolete cinema format expectation. Explicit height/width
fixture must convert to width/height; ambiguous source order remains visible
as provenance only. Six assertions on the exact formatOptions implementation
in V8 passed; three static checks on this test update passed. Minimal local
Chromium 144.0.7559.96 set_content/title check succeeded, but this updated
V2 smoke test has NOT been executed. CMA DNS lookup and direct web API
request failed again; institutional CC0 policy and API docs accessible:
https://www.clevelandart.org/open-access-api. No candidate promoted,
no deployment, no public browser test. IA suspended.

2026-12-26: fixtures aligned with the latest special-collection gate.
Seven isolated assertions in local Chromium 144.0.7559.96 on copied
validation functions and equivalent synthetic rows passed (99/100/101
counts, explicit and ambiguous cinema formats, missing cinema and Corsica
evidence). Full updated browser smoke not executed; public test not run.
CMA DNS and direct API web access failed again. Institutional policy
https://www.clevelandart.org/open-access and API documentation
https://openaccess-api.clevelandart.org/ accessible; API v5 dated
2026-12-17, compatibility must be checked before live ingestion.
No real image or rights validation, no catalogue promotion or deployment.
IA suspended.

2026-12-27: synthetic smoke fixtures repaired after the production gate
made institution mandatory; added explicit empty-institution and empty-artist
rejection scenarios. Ten assertions against the exact validation code in
V8 using equivalent synthetic rows passed (HTML blob 2bb62ec8a4271b4fa4a8e5499463d986c563c0a4).
Minimal Chromium 144.0.7559.96 title check passed; full revised smoke not
executed, no public browser test. CMA policy verified at
https://www.clevelandart.org/open-access-api ; local API DNS failed (curl 6)
and direct API web request unavailable. No real catalogue promotion,
deployment or payment. IA suspended.
2026-12-28: repaired synthetic browser fixtures after the universal
dimensions_source gate was added. Every standard fixture now has a notice
URL; added a missing-source rejection scenario. Eight checks (six on exact
production validation functions in V8 with equivalent synthetic records,
two static fixture checks) passed. Local Chromium 144.0.7559.96 minimal
set_content/title check succeeded; full revised V2 browser test and public
test NOT executed. CMA official CC0 policy and API v5 docs consulted:
https://www.clevelandart.org/open-access-api
https://openaccess-api.clevelandart.org/api/docs
Grouped API direct web access failed and local DNS lookup failed again.
No actual artwork/image promotion, deployment, paid workflow or AI.

"""
import functools
import json
import http.server
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1] / 'v2'
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50"><rect width="40" height="50" fill="gray"/></svg>'


def run():
    rows = [dict(id=str(i), title_fr=f'Épreuve {i:03d}', title_original=f'Fixture {i:03d}',
                 artist='Test local', institution='Musée fictif — test uniquement', rights_verified=True, image_verified=True, title_fr_reviewed=True, dimensions_verified=True,
                 original_dimensions='30 × 40 cm', dimensions_source=f'https://fixture.invalid/notice/{i}', source_url=f'https://fixture.invalid/notice/{i}', rights_url='https://fixture.invalid/rights',
                 image_url=f'https://fixture.invalid/{i}.svg', preview_width=40, preview_height=50,
                 image_audit=dict(bytes=100, sha256=f'{i:064x}', checked_at='2026-12-23T09:00:00Z'),
                 category='Peinture') for i in range(100)]
    cinema_evidence = dict(cinema_poster_verified=True,
                           cinema_poster_evidence_url='https://fixture.invalid/poster',
                           dimensions_source='https://fixture.invalid/dimensions')
    rows[0].update(category='Affiches de cinéma', original_dimensions='160 × 120 cm (hauteur × largeur)',
                   geography='Corse', geography_verified=True, geography_evidence='Fixture locale uniquement',
                   geography_evidence_url='https://fixture.invalid/geography', **cinema_evidence)
    rows[2].update(category='Affiches de cinéma', original_dimensions='120 × 160 cm (ordre de la notice)',
                   **cinema_evidence)
    rows.append(dict(rows[1], id='unverified', title_fr='Interdite', rights_verified=False,
                     source_url='https://fixture.invalid/notice/100', image_url='https://fixture.invalid/unverified.svg',
                     image_audit=dict(bytes=100, sha256=f'{100:064x}', checked_at='2026-12-23T09:00:00Z')))
    rows.append(dict(rows[1], id='broken', title_fr='Image cassée', source_url='https://fixture.invalid/notice/101',
                     image_url='https://fixture.invalid/broken.svg',
                     image_audit=dict(bytes=100, sha256=f'{101:064x}', checked_at='2026-12-23T09:00:00Z')))
    # These synthetic rows must be excluded by the current special-collection gate.
    rows.append(dict(rows[1], id='unproven-cinema', title_fr='Cinéma sans preuve',
                     category='Affiches de cinéma', source_url='https://fixture.invalid/notice/102',
                     image_url='https://fixture.invalid/102.svg',
                     image_audit=dict(bytes=100, sha256=f'{102:064x}', checked_at='2026-12-23T09:00:00Z')))
    rows.append(dict(rows[1], id='unproven-corse', title_fr='Corse sans preuve',
                     category='Corse', geography='Corse', geography_verified=True, geography_evidence='Fixture sans lien',
                     source_url='https://fixture.invalid/notice/103', image_url='https://fixture.invalid/103.svg',
                     image_audit=dict(bytes=100, sha256=f'{103:064x}', checked_at='2026-12-23T09:00:00Z')))
    # A missing institutional identity must not count towards the minimum.
    rows.append(dict(rows[1], id='no-institution', title_fr='Institution absente',
                     institution='', source_url='https://fixture.invalid/notice/104',
                     image_url='https://fixture.invalid/104.svg',
                     image_audit=dict(bytes=100, sha256=f'{104:064x}', checked_at='2026-12-23T09:00:00Z')))
    rows.append(dict(rows[1], id='no-artist', title_fr='Auteur absent',
                     artist='', source_url='https://fixture.invalid/notice/105',
                     image_url='https://fixture.invalid/105.svg',
                     image_audit=dict(bytes=100, sha256=f'{105:064x}', checked_at='2026-12-23T09:00:00Z')))
    rows.append(dict(rows[1], id='no-dimensions-source', title_fr='Dimensions sans source',
                     dimensions_source='', source_url='https://fixture.invalid/notice/106',
                     image_url='https://fixture.invalid/106.svg',
                     image_audit=dict(bytes=100, sha256=f'{106:064x}', checked_at='2026-12-23T09:00:00Z')))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            args = ['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu']
            if os.getenv('CHROMIUM_SINGLE_PROCESS') == '1':
                args += ['--no-zygote', '--single-process']
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN', '/usr/bin/chromium'), args=args, timeout=10000)
            print('Chromium', browser.version, flush=True)
            url = f'http://127.0.0.1:{server.server_port}/index.html'
            # Reuse a single context in single-process mode; clear storage between scenarios.
            context = browser.new_context(viewport={'width': 1440, 'height': 850})
            page = context.new_page()
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            in_memory = os.getenv('FIFOUTHEQUE_DOM_ONLY') == '1'
            fixture = rows[:99]
            def load(saved=None):
                if not in_memory:
                    page.goto(url, timeout=10000)
                    return
                # No network navigation: inject synthetic fetch, image and storage adapters.
                import base64
                payload = json.dumps(fixture, ensure_ascii=False).replace('</', '<\\/')
                image = 'data:image/svg+xml;base64,' + base64.b64encode(SVG.encode()).decode()
                setup = f"""<script>
                const fixture={payload};
                const store=new Map(Object.entries({json.dumps(saved or {})}));
                Object.defineProperty(window,'localStorage',{{configurable:true,value:{{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),clear:()=>store.clear()}}}});
                window.snapshotFixtureStorage=()=>Object.fromEntries(store);
                window.fetch=async()=>({{ok:true,json:async()=>fixture}});
                const original=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
                Object.defineProperty(HTMLImageElement.prototype,'src',{{configurable:true,get:original.get,set(v){{original.set.call(this,String(v).includes('broken')?'data:image/png;base64,invalid':{json.dumps(image)});}}}});
                </script>"""
                # A fresh document and JS global for every synthetic reload.
                page.goto('about:blank', timeout=10000)
                html=(ROOT/'index.html').read_text(encoding='utf-8')
                page.set_content(html.replace('<script type="module">', setup+'<script type="module">', 1), timeout=10000)
            if not in_memory:
                page.route('https://fixture.invalid/**', lambda route: route.fulfill(status=404, body='') if 'broken' in route.request.url else route.fulfill(content_type='image/svg+xml', body=SVG))
                page.route('**/catalogue-validated.json', lambda route: route.fulfill(json=fixture))
            load()
            expect(page.locator('#status')).to_contain_text('minimum de 100')
            expect(page.locator('article')).to_have_count(0)
            expect(page.locator('#order')).to_be_disabled()
            print('PASS Chromium: initial 100-work minimum enforced', flush=True)
            fixture = rows
            for width in (1440, 390):
                page.set_viewport_size({'width': width, 'height': 850})
                load()
                page.evaluate('localStorage.clear()')
                load()
                expect(page).to_have_title('La Fifoutheque')
                expect(page.locator('#status')).to_have_text('101 œuvres')
                expect(page.locator('article')).to_have_count(24)
                expect(page.locator('#prev')).to_be_disabled()
                for _ in range(4):
                    page.locator('#next').click()
                expect(page.locator('article')).to_have_count(5)
                expect(page.locator('#next')).to_be_disabled()
                for rejected in ('interdite', 'cinema sans preuve', 'corse sans preuve', 'institution absente', 'auteur absent', 'dimensions sans source'):
                    page.locator('#q').fill(rejected)
                    expect(page.locator('article')).to_have_count(0)
                page.locator('#q').fill('')
                page.locator('#geography').select_option('Corse')
                expect(page.locator('article')).to_have_count(1)
                page.locator('#category').select_option('Peinture')
                expect(page.locator('article')).to_have_count(0)
                page.locator('#category').select_option('Affiches de cinéma')
                expect(page.locator('article')).to_have_count(1)
                page.locator('#geography').select_option('')
                page.locator('#category').select_option('')
                page.locator('#q').fill('epreuve 000')
                expect(page.locator('article')).to_have_count(1)
                article = page.locator('article')
                article.scroll_into_view_if_needed()
                expect(article.locator('button')).to_be_enabled()
                expect(article.locator('select').nth(0)).to_contain_text('Format original : 120 × 160 cm (largeur × hauteur)')
                page.locator('#q').fill('epreuve 002')
                expect(article.locator('select').nth(0)).not_to_contain_text('Format original :')
                expect(article).to_contain_text('120 × 160 cm (ordre de la notice)')
                page.locator('#q').fill('epreuve 000')
                article.scroll_into_view_if_needed()
                expect(article.locator('button')).to_be_enabled()
                article.locator('select').nth(0).select_option('70 × 50 cm')
                article.locator('select').nth(1).select_option('Toile')
                article.locator('select').nth(2).select_option('Protection mate')
                article.locator('button').click()
                expect(page.locator('#total')).to_contain_text('74,00')
                if in_memory:
                    load(page.evaluate('snapshotFixtureStorage()'))
                else:
                    page.reload(timeout=10000)
                expect(page.locator('#total')).to_contain_text('74,00')
                page.locator('#order').click()
                expect(page.locator('#confirmation')).to_contain_text('Aucun paiement')
                page.locator('#cart button').click()
                expect(page.locator('#order')).to_be_disabled()
                page.locator('#q').fill('image cassee')
                article.scroll_into_view_if_needed()
                expect(article).to_contain_text('Image indisponible')
                expect(article.locator('button')).to_be_disabled()
                assert not errors, errors
                print(f'PASS Chromium {width}px ({"DOM simulé" if in_memory else "HTTP local"}): pagination, accent search, filters, rights exclusion, original format, price, cart reload, fake order, broken image', flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__ == '__main__':
    run()
