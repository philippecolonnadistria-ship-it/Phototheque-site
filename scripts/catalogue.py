import json, urllib.request, urllib.parse, time, concurrent.futures
from pathlib import Path
CATS=['Art japonais','Botanique','Corse rétro','Cartographie','Art graphique','Photographies anciennes','Cabinet de curiosités','Grands maîtres','Art contemporain']
TERMS=[['Hokusai','Hiroshige','Utamaro','Japanese woodblock landscape','ukiyo-e'],['botanical','flower print','rose','orchid','plant engraving'],['Corsica','Ajaccio','Bonifacio','Mediterranean landscape'],['map','atlas','cartography','world map'],['poster','Toulouse-Lautrec','Mucha','Art Nouveau','graphic design'],['Eugène Atget','photograph architecture','Paris photograph','albumen print','landscape photograph'],['Audubon','bird print','shell engraving','insect print','natural history'],['Monet','Van Gogh','Renoir','Cézanne','Degas','Rembrandt','landscape painting','still life','impressionism','Turner'],['Mondrian','Kandinsky','abstract painting','geometric composition','modernist print']]
path=Path('catalogue-public.json')
items={p['id']:p for p in json.loads(path.read_text())} if path.exists() else {}
def get(url,params):
    req=urllib.request.Request(url+'?'+urllib.parse.urlencode(params),headers={'User-Agent':'MaisonDuTirage public-domain catalogue/1.0'})
    with urllib.request.urlopen(req,timeout=25) as r: return json.load(r)['data']
def query(c,q,page):
    out=[]
    try:
        data=get('https://api.artic.edu/api/v1/artworks/search',{'q':q,'query[term][is_public_domain]':'true','limit':100,'page':page,'fields':'id,title,artist_title,date_display,image_id,is_public_domain'})
        for p in data:
            if p.get('is_public_domain') is not True or not p.get('image_id'): continue
            root='https://www.artic.edu/iiif/2/'+p['image_id']
            out.append(dict(id='m'+str(p['id']),title=p['title'],artist=p.get('artist_title') or 'Artiste non renseigné',date=p.get('date_display') or '',cat=CATS[c],img=root+'/full/843,/0/default.jpg',hd=root+'/full/full/0/default.jpg',source='https://www.artic.edu/artworks/'+str(p['id']),museum='Art Institute of Chicago',license='CC0 1.0',licenseUrl='https://creativecommons.org/publicdomain/zero/1.0/',status='Domaine public indiqué par API ; fichier à contrôler',demo=False))
    except Exception as e: print(q,page,e,flush=True)
    try:
        data=get('https://openaccess-api.clevelandart.org/api/artworks/',{'q':q,'cc0':1,'has_image':1,'limit':100,'skip':(page-1)*100})
        for p in data:
            images=p.get('images') or {}
            web=images.get('web') or {}
            hd=images.get('full') or images.get('print') or {}
            if p.get('share_license_status')!='CC0' or not web.get('url') or not hd.get('url'): continue
            accession=p['accession_number']
            out.append(dict(id='c'+accession,title=p['title'],artist=' · '.join(x.get('description') or x.get('name') or '' for x in p.get('creators',[])) or 'Artiste non renseigné',date=p.get('creation_date') or '',cat=CATS[c],img=web['url'],hd=hd['url'],source='https://www.clevelandart.org/art/'+accession,museum='Cleveland Museum of Art',license='CC0 1.0',licenseUrl='https://creativecommons.org/publicdomain/zero/1.0/',status='CC0 indiqué par API ; fichier à contrôler',demo=False))
    except Exception as e: print('Cleveland',q,page,e,flush=True)
    return out
seen_images={p['img'] for p in items.values()}
for page in range(1,13):
    jobs=[(c,q,page) for c,qs in enumerate(TERMS) for q in qs]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for batch in pool.map(lambda x:query(*x),jobs):
            for p in batch:
                if len(items)<20000 and p['id'] not in items and p['img'] not in seen_images:
                    items[p['id']]=p
                    seen_images.add(p['img'])
            time.sleep(.25)
    print('Notices:',len(items),flush=True)
    if len(items)>=20000: break
if not items: raise RuntimeError('Aucune notice reçue')
path.write_text(json.dumps(list(items.values()),ensure_ascii=False),encoding='utf-8')
