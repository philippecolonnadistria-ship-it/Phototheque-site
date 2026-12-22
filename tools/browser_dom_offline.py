"""La Fifoutheque: Chromium DOM smoke test, no navigation or network.
Synthetic catalogue and images injected into an in-memory copy only.
This does not validate HTTP navigation, real images, rights or deployment.
Run: python tools/browser_dom_offline.py (Playwright + Chromium required).

2026-12-22: PASS at 1280px and 390px, Chromium 144, using index.html
whose Git blob SHA was verified locally: 7d13455ad76346e3d8d15a1841902630d5be2732.
HTTP and data URL navigation remain blocked by administrator policy.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1] / 'v2'

def run():
    rows = [dict(id=str(i), title_fr=f'Épreuve {i:02d}', title_original=f'Fixture {i:02d}',
                 artist='Test local', rights_verified=True, image_verified=True,
                 image_url=f'https://fixture.invalid/{i}.svg', category='Estampes',
                 geography='Corse' if i < 2 else 'Paris', geography_verified=i != 1,
                 geography_evidence='Fixture only', original_dimensions='40 × 50 cm',
                 source_url='https://fixture.invalid/notice', rights_url='https://fixture.invalid/rights') for i in range(25)]
    rows.append(dict(rows[0], id='unverified', title_fr='Interdite', rights_verified=False))
    rows.append(dict(rows[0], id='broken', title_fr='Image cassée', image_url='https://fixture.invalid/broken.svg', geography=''))
    # Map image requests to synthetic data in the DOM, not to real sources.
    shim = '''<script>
    const fixtureRows = ROWS;
    window.fetch = async (url) => {
      if (url !== './catalogue-validated.json') throw Error('Unexpected fetch: '+url);
      return new Response(JSON.stringify(fixtureRows), {status:200});
    };
    const srcDescriptor = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
    Object.defineProperty(HTMLImageElement.prototype,'src',{
      get:srcDescriptor.get, set(url){
        if (!url.startsWith('https://fixture.invalid/')) throw Error('Unexpected image: '+url);
        srcDescriptor.set.call(this,url.includes('broken')?'data:image/png;base64,invalid':
        'data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50"><rect width="40" height="50" fill="gray"/></svg>'));
      }
    });
    </script>'''.replace('ROWS',json.dumps(rows,ensure_ascii=True))
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    marker = '<script type="module">'
    assert html.count(marker) == 1, 'Expected one module script'
    html = html.replace(marker, shim + marker, 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN','/usr/bin/chromium'), args=['--no-sandbox'])
        for width in (1280,390):
            page = browser.new_page(viewport={'width':width,'height':850}, offline=True)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.set_content(html)
            expect(page).to_have_title('La Fifoutheque')
            expect(page.locator('#status')).to_have_text('26 œuvres')
            expect(page.locator('article')).to_have_count(24)
            page.locator('#next').click()
            expect(page.locator('article')).to_have_count(2)
            expect(page.locator('#next')).to_be_disabled()
            page.locator('#geography').select_option('Corse')
            expect(page.locator('article')).to_have_count(1)
            expect(page.locator('article')).to_contain_text('Épreuve 00')
            page.locator('#geography').select_option('')
            page.locator('#category').select_option('Estampes')
            expect(page.locator('#status')).to_have_text('26 œuvres')
            page.locator('#q').fill('interdite')
            expect(page.locator('article')).to_have_count(0)
            page.locator('#q').fill('epreuve 00')
            expect(page.locator('article')).to_have_count(1)
            article = page.locator('article')
            article.scroll_into_view_if_needed()
            expect(article.locator('button')).to_be_enabled()
            expect(article).to_contain_text('Dimensions originales : 40 × 50 cm')
            expect(article.locator('a')).to_have_count(2)
            article.locator('select').nth(0).select_option('3900')
            article.locator('select').nth(1).select_option('2500')
            article.locator('select').nth(2).select_option('1000')
            article.locator('button').click()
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
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow'
            print(f'PASS Chromium DOM {width}px: pagination, filters, provenance, search, price, cart, fake order, broken image, no overflow')
            page.close()
        browser.close()
    print('Synthetic DOM test only; HTTP navigation and public deployment not tested.')

if __name__ == '__main__':
    run()
