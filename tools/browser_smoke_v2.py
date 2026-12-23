"""Local Chromium smoke test. Synthetic fixtures only, never deploy.
Run: python tools/browser_smoke_v2.py (requires Playwright and Chromium).
2026-12-21: attempted local HTTP navigation; blocked by browser administrator
policy before assertions. No browser pass claimed.
"""
import functools
import http.server
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1] / 'v2'
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50"><rect width="40" height="50" fill="gray"/></svg>'

def run():
    rows = [dict(id=str(i), title_fr=f'Épreuve {i:02d}', title_original=f'Fixture {i:02d}',
                 artist='Test local', rights_verified=True, image_verified=True, title_fr_reviewed=True, dimensions_verified=True,
                 original_dimensions='30 × 40 cm', source_url=f'https://fixture.invalid/notice/{i}', rights_url='https://fixture.invalid/rights',
                 image_url=f'https://fixture.invalid/{i}.svg', preview_width=40, preview_height=50, image_audit=dict(bytes=100, sha256=f'{i:064x}', checked_at='2026-12-23T09:00:00Z')) for i in range(25)]
    rows.append(dict(rows[0], id='unverified', title_fr='Interdite', rights_verified=False, image_url='https://fixture.invalid/unverified.svg'))
    rows.append(dict(rows[0], id='broken', title_fr='Image cassée', image_url='https://fixture.invalid/broken.svg'))
    for j, row in enumerate(rows):
        if row is not None:
            row['source_url'] = f'https://fixture.invalid/notice/{j}'
            row['image_audit'] = dict(bytes=100, sha256=f'{j:064x}', checked_at='2026-12-23T09:00:00Z')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width in (1280, 390):
                page = browser.new_page(viewport={'width': width, 'height': 850})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.route('**/catalogue-validated.json', lambda route: route.fulfill(json=rows))
                page.route('https://fixture.invalid/**', lambda route: route.fulfill(status=404, body='') if 'broken' in route.request.url else route.fulfill(content_type='image/svg+xml', body=SVG))
                page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
                expect(page).to_have_title('La Fifoutheque')
                expect(page.locator('#status')).to_have_text('26 œuvres')
                expect(page.locator('article')).to_have_count(24)
                expect(page.locator('#prev')).to_be_disabled()
                page.locator('#next').click()
                expect(page.locator('article')).to_have_count(2)
                expect(page.locator('#next')).to_be_disabled()
                page.locator('#q').fill('interdite')
                expect(page.locator('article')).to_have_count(0)
                page.locator('#q').fill('epreuve 00')
                expect(page.locator('article')).to_have_count(1)
                article = page.locator('article')
                article.scroll_into_view_if_needed()
                expect(article.locator('button')).to_be_enabled()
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
                print(f'PASS Chromium {width}px: pagination, accent search, rights exclusion, price, cart, fake order, broken image')
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__ == '__main__':
    run()
