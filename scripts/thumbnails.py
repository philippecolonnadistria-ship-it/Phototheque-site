import json, re, urllib.request, concurrent.futures, io, time
from pathlib import Path
from PIL import Image
root=Path('thumbs');root.mkdir(exist_ok=True)
data=json.loads(Path('catalogue-public.json').read_text())
curated=json.loads(re.search(r'const curated=(\[\{.*?\}\]); const products=',Path('index.html').read_text(),re.S).group(1))
groups={}
for p in data: groups.setdefault(p['cat'],[]).append(p)
selection=sorted(curated, key=lambda p: not p['id'].startswith('cin-'))
for group in groups.values(): selection.extend(group[:25])
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'MaisonDuTirage/1.0 (public domain art catalogue)','Accept':'image/*, application/json'})
    with urllib.request.urlopen(req,timeout=18) as res: return res.read(18000000)
def work(p):
    ident=p['id']
    if not re.fullmatch(r'[a-zA-Z0-9._-]+',ident): return None
    target=root/(ident+'.jpg')
    if target.exists():
        try:
            with Image.open(target) as im: im.verify()
            return ident
        except Exception: target.unlink()
    urls=[p['img']]
    if p.get('museum')=='Art Institute of Chicago':
        urls.append(p['img'].replace('/843,/','/600,/'))
    for url in urls:
        try:
            raw=fetch(url)
            im=Image.open(io.BytesIO(raw)); im.load()
            if min(im.size)<100: continue
            im.thumbnail((800,800)); im.convert('RGB').save(target,'JPEG',quality=84,optimize=True)
            return ident
        except Exception as e: print(ident,str(e)[:160],flush=True)
    return None
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(work,selection))
good=sorted(set(x for x in results if x))
print('Verified thumbnails:',len(good),'of',len(selection),flush=True)
if not good: raise RuntimeError('No valid museum images downloaded')
Path('thumbs-index.json').write_text(json.dumps(good))
