"""La Fifoutheque: Chromium offline DOM smoke test, no navigation or network.
Synthetic catalogue only. Does not verify real images, HTTP serving or hosting.
Run: python tools/browser_smoke_offline.py
"""
import json
import os
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1] / 'v2'
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50"><rect width="40" height="50" fill="gray"/></svg>'

def fixture():
    rows = [dict(id=str(i), title_fr=f'Épreuve {i:02d}', title_original=f'Fixture {i:02d}', artist='Test local', category='Estampes', rights_verified=True, image_verified=True, title_fr_reviewed=True, dimensions_verified=True, original_dimensions='30 × 40 cm', source_url=f'https://fixture.invalid/notice/{i}', rights_url='https://fixture.invalid/rights', image_url=f'https://fixture.invalid/{i}.svg', preview_width=40, preview_height=50, image_audit=dict(bytes=100, sha256=f'{i:064x}', checked_at='2026-12-23T09:00:00Z')) for i in range(100)]
    rows.append(dict(rows[0], id='unverified', title_fr='Interdite', rights_verified=False, image_url='https://fixture.invalid/unverified.svg'))
    rows.append(dict(rows[0], id='broken', title_fr='Image cassée', image_url='https://fixture.invalid/broken.svg'))
    for i, row in enumerate(rows):
        row['source_url'] = f'https://fixture.invalid/notice/{i}'
        row['image_audit'] = dict(bytes=100, sha256=f'{i:064x}', checked_at='2026-12-23T09:00:00Z')
    return rows

def offline_html(html, rows):
    marker = '<script type="module">'
    assert html.count(marker) == 1, 'Expected exactly one app module'
    payload = json.dumps(rows, ensure_ascii=True).replace('<', '\\u003c')
    image = json.dumps('data:image/svg+xml,' + quote(SVG))
    setup = '''<script>
const fixtureRows = %s;
const fixtureImage = %s;
window.fetch = async (url) => {
  if (String(url) !== './catalogue-validated.json') throw Error('Unexpected request: '+url);
  return new Response(JSON.stringify(fixtureRows),{headers:{'Content-Type':'application/json'}});
};
const imageSrc = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
Object.defineProperty(HTMLImageElement.prototype,'src',{...imageSrc,set(v){
  if (!String(v).startsWith('https://fixture.invalid/')) throw Error('Unexpected image: '+v);
  imageSrc.set.call(this,String(v).endsWith('/broken.svg')?'data:image/png;base64,AAAA':fixtureImage);
}});
const store = new Map();
Object.defineProperty(window,'localStorage',{value:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)},configurable:true});
</script>''' % (payload, image)
    return html.replace(marker, setup + marker, 1)

def run():
    html = offline_html((ROOT / 'index.html').read_text(encoding='utf-8'), fixture())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN', '/usr/bin/chromium'), args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'], timeout=10000)
        for width in (1280,390):
            page = browser.new_page(viewport={'width':width,'height':850}, offline=True)
            page.set_default_timeout(5000)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.set_content(html, timeout=10000)
            expect(page).to_have_title('La Fifoutheque')
            expect(page.locator('#status')).to_have_text('101 œuvres')
            expect(page.locator('article')).to_have_count(24)
            expect(page.locator('#prev')).to_be_disabled()
            page.locator('#next').click()
            expect(page.locator('#page')).to_have_text('2 / 5')
            page.locator('#q').fill('interdite')
            expect(page.locator('article')).to_have_count(0)
            page.locator('#q').fill('epreuve 00')
            article = page.locator('article')
            expect(article).to_have_count(1)
            article.scroll_into_view_if_needed()
            expect(article.locator('button')).to_be_enabled()
            article.locator('select').nth(0).select_option('50 × 70 cm')
            article.locator('select').nth(1).select_option('Toile')
            article.locator('select').nth(2).select_option('Protection mate')
            article.locator('button').click()
            expect(page.locator('#total')).to_contain_text('74,00')
            assert page.evaluate("JSON.parse(localStorage.getItem('la-fifoutheque:v2:cart'))[0].price") == 7400
            page.locator('#order').click()
            expect(page.locator('#confirmation')).to_contain_text('Aucun paiement')
            page.locator('#cart button').click()
            expect(page.locator('#order')).to_be_disabled()
            page.locator('#q').fill('image cassee')
            article.scroll_into_view_if_needed()
            expect(article).to_contain_text('Image indisponible')
            expect(article.locator('button')).to_be_disabled()
            assert not errors, errors
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'Horizontal overflow'
            print(f'PASS offline Chromium DOM {width}px — synthetic catalogue, not HTTP or public')
            page.close()
        browser.close()

if __name__ == '__main__':
    run()

# Journal 2026-12-23 : py_compile OK ; Chromium local hors ligne, DOM synthétique,
# PASS 1280 et 390 px, sur la copie du HTML jusqu'à </script> (13 499 caractères,
# FNV1a f83a3fca correspondant à la source blob 0879cba6f1a17d54c0fd3e1622898ccb3fd2a796).
# Les requêtes catalogue et images ainsi que localStorage sont simulées, pas de test HTTP,
# ni test public. Navigation Chromium de test HTTPS : ERR_BLOCKED_BY_ADMINISTRATOR.
# API AIC directe : DNS local en échec ; documentation AIC consultée,
# https://api.artic.edu/docs/ ; politique images et API 3035 inaccessibles via web.
# CMA : https://www.clevelandart.org/open-access-api ; API v5 annoncée par le musée.
# Aucune œuvre réelle promue, aucun déploiement, aucune dépense, IA suspendue.
