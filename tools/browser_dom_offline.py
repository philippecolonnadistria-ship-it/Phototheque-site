"""Local-only Chromium test of La Fifoutheque. Synthetic fixtures, no external traffic."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(os.environ.get('FIF_ROOT', Path(__file__).resolve().parents[1] / 'v2'))
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50"><rect width="40" height="50" fill="gray"/></svg>'

def run():
    rows = [dict(id=str(i), title_fr=f'Épreuve {i:02d}', title_original=f'Fixture {i:02d}', artist='Test local', rights_verified=True, image_verified=True, title_fr_reviewed=True, dimensions_verified=True, image_url=f'https://fixture.invalid/{i}.svg', preview_width=40, preview_height=50, image_audit=dict(bytes=100, sha256=f'{i:064x}', checked_at='2026-12-23T09:00:00Z'), category='Paysages' if i < 12 else 'Portraits', geography='Corse' if i == 0 else '', geography_verified=i == 0, geography_evidence='Fixture only' if i == 0 else '', original_dimensions='30 × 40 cm', source_url=f'https://fixture.invalid/notice/{i}', rights_url='https://fixture.invalid/rights') for i in range(100)]
    rows.extend([dict(rows[0], id='unverified', title_fr='Interdite', rights_verified=False, image_url='https://fixture.invalid/unverified.svg'), dict(rows[1], id='broken', title_fr='Image cassée', image_url='https://fixture.invalid/broken.svg')])
    rows.extend([None, dict(rows[0], id='unreviewed', image_url='https://fixture.invalid/unreviewed.svg', title_fr='Non relu', title_fr_reviewed=False), dict(rows[0], id='undimensioned', image_url='https://fixture.invalid/undimensioned.svg', title_fr='Sans dimensions', dimensions_verified=False), dict(rows[0], id='dup', image_url='https://fixture.invalid/dup1.svg'), dict(rows[0], id='dup', image_url='https://fixture.invalid/dup2.svg')])
    for j, row in enumerate(rows):
        if row is not None:
            row['source_url'] = f'https://fixture.invalid/notice/{j}'
            row['image_audit'] = dict(bytes=100, sha256=f'{j:064x}', checked_at='2026-12-23T09:00:00Z')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN', '/usr/bin/chromium'), args=['--no-sandbox'])
        print('Chromium', browser.version)
        # Boundary: the catalogue must fail closed with 99 valid records and open with 100.
        for n in (99, 100):
            gate = browser.new_page()
            gate.route('**/*', lambda r: r.abort())
            gate.evaluate('''([rows, svg])=>{window.fetch=async()=>({ok:true,json:async()=>rows});const d=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{get:d.get,set(v){if(v.startsWith('https://fixture.invalid/'))d.set.call(this,'data:image/svg+xml,'+encodeURIComponent(svg));else throw Error('Unexpected image URL')}})}''', [rows[:n], SVG])
            gate.set_content((ROOT / 'index.html').read_text(encoding='utf-8'), wait_until='load')
            if n == 99:
                expect(gate.locator('#status')).to_contain_text('minimum de 100 œuvres')
                expect(gate.locator('article')).to_have_count(0)
                expect(gate.locator('#order')).to_be_disabled()
            else:
                expect(gate.locator('#status')).to_have_text('100 œuvres')
                expect(gate.locator('article')).to_have_count(24)
            gate.close()
        for width in (1440, 390):
            page = browser.new_page(viewport={'width': width, 'height': 850})
            errors, unexpected = [], []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.route('**/*', lambda r: (unexpected.append(r.request.url), r.abort()))
            # Offline DOM execution: no navigation, no external traffic, fixtures only.
            page.evaluate('''([rows, svg])=>{window.fetch=async()=>({ok:true,json:async()=>rows});const d=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{get:d.get,set(v){if(v.startsWith('https://fixture.invalid/'))d.set.call(this,v.includes('broken')?'data:image/png;base64,broken':'data:image/svg+xml,'+encodeURIComponent(svg));else throw Error('Unexpected image URL')}})}''', [rows, SVG])
            page.set_content((ROOT / 'index.html').read_text(encoding='utf-8'), wait_until='load')
            expect(page).to_have_title('La Fifoutheque')
            expect(page.locator('#status')).to_have_text('101 œuvres')
            expect(page.locator('article')).to_have_count(24)
            expect(page.locator('#prev')).to_be_disabled()
            page.locator('#next').click()
            expect(page.locator('article')).to_have_count(24)
            for _ in range(3): page.locator('#next').click()
            expect(page.locator('article')).to_have_count(5)
            expect(page.locator('#page')).to_have_text('5 / 5')
            expect(page.locator('#next')).to_be_disabled()
            page.locator('#category').select_option('Paysages')
            expect(page.locator('article')).to_have_count(13)
            page.locator('#geography').select_option('Corse')
            expect(page.locator('article')).to_have_count(1)
            expect(page.locator('article')).to_contain_text('Lieu représenté : Corse')
            expect(page.locator('article')).to_contain_text('Dimensions originales : 30 × 40 cm')
            expect(page.locator('article a')).to_have_count(2)
            page.locator('#category').select_option('')
            page.locator('#geography').select_option('')
            page.locator('#q').fill('interdite')
            expect(page.locator('article')).to_have_count(0)
            page.locator('#q').fill('epreuve 00')
            expect(page.locator('article')).to_have_count(1)
            article = page.locator('article')
            article.scroll_into_view_if_needed()
            expect(article.locator('button')).to_be_enabled()
            for i, val in enumerate(('50 × 70 cm', 'Toile', 'Protection mate')): article.locator('select').nth(i).select_option(label=val)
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
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow'
            assert not errors, errors
            assert not unexpected, unexpected
            print(f'PASS {width}px: pagination, filters, provenance, accent search, rights exclusion, price, cart, fake order, broken image, no overflow, no unexpected traffic')
            page.close()
        browser.close()
if __name__ == '__main__': run()

# 2026-12-24: test harness aligned with current 100-item minimum, 24-item pages,
# and distinct option labels. All fixtures synthetic; never publish them.
# Local Chromium 144.0.7559.96: minimal set_content/module/mocked fetch probe passed;
# full V2 test not run. Direct data: navigation blocked by administrator; API DNS failed.
# No public browser test, no validated catalogue promotion, no deployment.
