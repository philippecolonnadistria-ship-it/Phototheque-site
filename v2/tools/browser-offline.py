"""La Fifoutheque — local Chromium UI test, in-memory fixture transport.
No external requests, no real artworks, no deployment. Requires local Playwright + Chromium.
Usage: python tools/browser-offline.py [index.html]

2026-12-22: Chromium 144.0.7559.96, source Git blob
8075d06cb1c9529baf5c7068ad7e9521f9410460, verified with git hash-object.
PASS desktop 1280x800; PASS mobile 390x844; PASS missing catalogue.
Normal page.goto blocked (ERR_BLOCKED_BY_ADMINISTRATOR), including intercepted test origin.
The in-memory DOM test does not certify HTTP hosting, real images or public navigation.
100 synthetic valid rows + one synthetic rejected row; no catalogue promoted.
2026-12-29: updated fixtures for current gate (institution and evidence URLs),
provenance link assertions, first price paragraph, and unexpected traffic checks.
9/9 synthetic assertions against the exact current validation functions in a JS engine
(Git blob 812bed844956c1c1a5e6e1e92e23e4e76483330e); old fixtures rejected 100% by current gate.
Minimal Chromium set_content probe succeeded locally; full updated browser suite not run.
No real images decoded. CMA API DNS and direct web endpoint still unavailable.
Institutional API DNS failure locally; direct AIC/CMA requests via web also inaccessible.
CMA policy: https://www.clevelandart.org/open-access
AIC documentation: https://api.artic.edu/docs/

2026-12-30 15h10: optional CHROMIUM_SINGLE_PROCESS=1 mode, one shared
context with a keeper page. Corrected stale-title regression expectation:
current index.html blob d9a0ea11a5903f82408acfb3fae4926a416ad694 retains
valid item test-2, replacing its title from the notice, alongside test-0.
Five minimal local Chromium 144.0.7559.96 DOM probes (1280/390 px) passed
with this context/page lifecycle, not the full V2 suite. Local HTTP probe
failed with ERR_BLOCKED_BY_ADMINISTRATOR; AIC and raw GitHub DNS unavailable
in the container. AIC API documentation accessible by web search.
Full revised UI suite not executed. No real catalogue, HTTP-local or public
V2 acceptance, no image promotion, deployment or AI.
"""
import base64
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

INDEX = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'index.html'
HTML = INDEX.read_bytes()
ORIGIN = 'https://fifoutheque.test'
PIXEL = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')

def fixture(i):
    return dict(id=f'test-{i}', title_fr=f'Épreuve fictive {i:03}', title_original=f'Test {i:03}',
                title_fr_reviewed=True, artist='Artiste fictif', institution='Musée fictif', category='Estampe' if i < 50 else 'Peinture',
                geography='Corse' if i == 0 else None, geography_verified=i == 0,
                geography_evidence='Fixture synthétique' if i == 0 else '',
                geography_evidence_url=f'{ORIGIN}/location/{i}' if i == 0 else None,
                original_dimensions='20 × 30 cm', dimensions_verified=True,
                dimensions_source=f'{ORIGIN}/notice/{i}',
                rights_verified=True, image_verified=True,
                source_url=f'{ORIGIN}/notice/{i}', rights_url=f'{ORIGIN}/rights',
                image_url=f'{ORIGIN}/image/{i}.png', preview_width=1, preview_height=1,
                image_audit=dict(bytes=68, sha256=f'{i:064x}', checked_at='2026-12-23T09:00:00Z'))

ROWS = [fixture(i) for i in range(100)]
ROWS.append(dict(fixture(100), rights_verified=False))

def run(context, viewport, missing_catalogue=False, below_minimum=False, restore=False):
    page = context.new_page()
    page.set_viewport_size(viewport)
    page.set_default_timeout(5000)
    errors, unexpected_requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    # Inject a fixture transport in an isolated about:blank document; no network navigation.
    # The application HTML/JS is otherwise unchanged. Image decode uses actual data PNGs.
    payload = json.dumps(ROWS[:99] if below_minimum else ROWS, ensure_ascii=True)
    pixel = base64.b64encode(PIXEL).decode('ascii')
    # Synthetic localStorage: about:blank has no stable origin in this test transport.
    # Check restored items independently of real browser-origin persistence.
    opts = '50 × 70 cm / Toile / Protection mate'
    seed = [
        dict(id='test-0', title=ROWS[0]['title_fr'], options=opts, price=7400),
        dict(id='test-0', title=ROWS[0]['title_fr'], options=opts, price=1),
        dict(id='test-1', title=ROWS[1]['title_fr'], options=opts, price=7400),
        dict(id='test-100', title=ROWS[100]['title_fr'], options=opts, price=7400),
        dict(id='test-2', title='Titre obsolète', options=opts, price=7400),
    ] if restore else []
    seed_json = json.dumps(json.dumps(seed, ensure_ascii=True), ensure_ascii=True)
    shim = f"""<script>
    const cartMemory = new Map([['la-fifoutheque:v2:cart', {seed_json}]]);
    Object.defineProperty(window, 'localStorage', {{configurable:true,value:{{
      getItem: key => cartMemory.get(key) ?? null,
      setItem: (key,value) => cartMemory.set(key,String(value))
    }}}});
    window.fetch = async (url) => {{
      if (url !== './catalogue-validated.json') throw Error('Unexpected request');
      return {{ok: {str(not missing_catalogue).lower()}, json: async () => {payload}}};
    }};
    const srcDescriptor=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
    Object.defineProperty(HTMLImageElement.prototype,'src',{{...srcDescriptor,set(url){{
      if (!url.startsWith('{ORIGIN}/image/')) throw Error('Unexpected image');
      srcDescriptor.set.call(this,url.endsWith('/1.png')?'data:image/png;base64,AAAA':'data:image/png;base64,{pixel}');
    }}}});
    </script>"""
    def reject_request(route):
        unexpected_requests.append(route.request.url)
        route.abort()
    page.route('**/*', reject_request)
    page.set_content(HTML.decode('utf-8').replace('<script type="module">',shim+'<script type="module">',1),wait_until='domcontentloaded')
    expect(page).to_have_title('La Fifoutheque')
    if missing_catalogue:
        expect(page.locator('#status')).to_contain_text('aucune œuvre publiée')
        expect(page.locator('#grid article')).to_have_count(0)
        expect(page.locator('#order')).to_be_disabled()
    elif below_minimum:
        expect(page.locator('#status')).to_contain_text('minimum de 100 œuvres validées non atteint')
        expect(page.locator('#grid article')).to_have_count(0)
        expect(page.locator('#order')).to_be_disabled()
    elif restore:
        expect(page.locator('#status')).to_have_text('100 œuvres')
        expect(page.locator('#cart > p')).to_have_count(2)
        expect(page.locator('#cart')).to_contain_text(ROWS[0]['title_fr'])
        expect(page.locator('#cart')).to_contain_text(ROWS[2]['title_fr'])
        expect(page.locator('#cart')).not_to_contain_text('Titre obsolète')
        expect(page.locator('#total')).to_contain_text('148,00')
        expect(page.locator('#order')).to_be_enabled()
        assert page.evaluate("""() => {
            const rows=JSON.parse(localStorage.getItem('la-fifoutheque:v2:cart'));
            return rows.length===2 && rows[0].id==='test-0' && rows[0].price===7400 &&
                   rows[1].id==='test-2' && rows[1].title==='Épreuve fictive 002' && rows[1].price===7400;
        }""")
        page.get_by_role('button', name='Retirer', exact=True).first.click()
        expect(page.locator('#total')).to_contain_text('74,00')
        page.get_by_role('button', name='Retirer', exact=True).click()
        expect(page.locator('#order')).to_be_disabled()
        assert page.evaluate("JSON.parse(localStorage.getItem('la-fifoutheque:v2:cart')).length===0")
    else:
        expect(page.locator('#status')).to_have_text('100 œuvres')
        expect(page.locator('#grid article')).to_have_count(24)
        expect(page.locator('#page')).to_have_text('1 / 5')
        page.locator('#next').click()
        expect(page.locator('#page')).to_have_text('2 / 5')
        expect(page.locator('#grid h2').first).to_have_text('Épreuve fictive 024')
        page.locator('#category').select_option('Peinture')
        expect(page.locator('#status')).to_have_text('50 œuvres')
        page.locator('#category').select_option('')
        page.locator('#geography').select_option('Corse')
        expect(page.locator('#grid article')).to_have_count(1)
        expect(page.locator('#grid')).to_contain_text('Lieu représenté : Corse')
        page.locator('#geography').select_option('')
        page.locator('#q').fill('epreuve fictive 000')
        card = page.locator('#grid article')
        expect(card).to_have_count(1)
        expect(card.locator('a')).to_have_count(4)
        expect(card.get_by_role('link', name='Justificatif des dimensions originales')).to_have_attribute('href', f'{ORIGIN}/notice/0')
        expect(card.get_by_role('link', name='Justificatif géographique')).to_have_attribute('href', f'{ORIGIN}/location/0')
        selects = card.locator('select')
        selects.nth(0).select_option(label='50 × 70 cm')
        selects.nth(1).select_option(label='Toile')
        selects.nth(2).select_option(label='Protection mate')
        expect(card.locator('form p').first).to_contain_text('74,00')
        card.locator('button').scroll_into_view_if_needed()
        expect(card.locator('button')).to_be_enabled()
        card.locator('button').click()
        expect(page.locator('#total')).to_contain_text('74,00')
        page.locator('#order').click()
        expect(page.locator('#confirmation')).to_contain_text('Aucun paiement')
        page.get_by_role('button', name='Retirer').click()
        expect(page.locator('#order')).to_be_disabled()
        page.locator('#q').fill('epreuve fictive 001')
        expect(card).to_contain_text('Image indisponible')
        expect(card.locator('button')).to_be_disabled()
        page.locator('#q').fill('epreuve fictive 100')
        expect(page.locator('#grid article')).to_have_count(0)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow'
    assert not errors, errors
    assert not unexpected_requests, unexpected_requests
    page.close()

with sync_playwright() as p:
    args = ['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu']
    if os.getenv('CHROMIUM_SINGLE_PROCESS') == '1':
        args += ['--no-zygote', '--single-process']
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH', '/usr/bin/chromium'),
                                headless=True, args=args, timeout=10000)
    print('Chromium', browser.version, flush=True)
    # One context and keeper page: restricted single-process Chromium must not
    # destroy its final page between scenarios. Each tested page has its own shim.
    context = browser.new_context()
    keeper = context.new_page()
    run(context, {'width': 1280, 'height': 800})
    print('PASS desktop: pagination, filters, rights gate, pricing, cart, fake order, broken image')
    run(context, {'width': 390, 'height': 844})
    print('PASS mobile: same scenarios')
    run(context, {'width': 390, 'height': 844}, missing_catalogue=True)
    print('PASS unavailable catalogue: no products, no order')
    run(context, {'width': 390, 'height': 844}, below_minimum=True)
    print('PASS 99 valid rows: catalogue and order blocked')
    run(context, {'width': 390, 'height': 844}, restore=True)
    print('PASS synthetic cart restoration: stale title corrected; altered price, rejected artwork, failed image excluded; removal persisted in shim')
    keeper.close()
    context.close()
    browser.close()
