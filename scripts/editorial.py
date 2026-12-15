import json,re,unicodedata,os
from pathlib import Path
from collections import Counter
import torch
from transformers import MarianMTModel, MarianTokenizer
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
def match(pattern,s): return re.search(pattern,s,re.I) is not None
def classify(p):
    t=norm(p['title']); a=norm(p.get('artist','')); c=p['cat']
    if match(r'^\s*(jar|vase|bowl|cup|amphora|alabastron|aryballos|amphoriskos|oinochoe|pyxis|kantharos|pitcher|dish|plate|saucer|teapot|fragment|figurine|statuette|coin|ring|necklace|bracelet|chair|table|cabinet|textile fragment|bottle|ewer|bead|seal|sword|helmet|box|basket|container|vessel|doll|miniature room)\b',t): return None
    if match(r'\b(corsica|corse|ajaccio|bastia|calvi|corte|sanguinaires|porto-vecchio|ile-rousse|bonifacio)\b',t):
        if match(r'\b(map|carte|atlas|plan of)\b',t): return 'Cartographie'
        if match(r'\b(view|port|harbor|harbour|vue|citadel|citadelle|bay|baie|island|ile|landscape|paysage|village|street|rue|coast|cote|town|city|ville|photograph|photographie)\b',t): return 'Corse rétro'
    if match(r'\b(map of|map showing|atlas|carte de|world map|city plan|plan of the city|cartographic)\b',t): return 'Cartographie'
    if match(r'\b(hokusai|hiroshige|utamaro|kuniyoshi|kunisada|shunsho|kiyonaga|harunobu|sharaku|eisen|toyokuni|yoshitoshi|shinsui|hasui|koson)\b',a) or match(r'\b(ukiyo-e|edo period|japanese woodblock)\b',t): return 'Art japonais'
    if match(r'\b(redoute|georg dionysius ehret|maria sibylla merian)\b',a) or match(r'\b(botanical|rosa [a-z]+|orchid|passiflora|tulip|lily|iris|flower study|flower studies|plant study|herbarium|botanique)\b',t): return 'Botanique'
    if match(r'\b(audubon|john gould)\b',a) or match(r'\b(falcon|parrot|heron|eagle|butterfly|moth|beetle|shellfish|octopus|natural history|zoological|ornithological)\b',t): return 'Cabinet de curiosités'
    if match(r'\b(toulouse-lautrec|mucha|cappiello|jules cheret|steinlen)\b',a) or match(r'\b(poster|affiche|advertisement|advertising|art nouveau|book cover|bookplate)\b',t): return 'Art graphique'
    if match(r'\b(atget|nadar|gustave le gray|carleton watkins|eugene cuvelier|alvin langdon coburn|alfred stieglitz|julia margaret cameron|edward steichen|william henry fox talbot)\b',a) or match(r'\b(albumen print|daguerreotype|photograph|photographic view|gelatin silver)\b',t): return 'Photographies anciennes'
    if match(r'\b(mondrian|kandinsky|malevich|klee|delaunay|kupka|el lissitzky)\b',a) or match(r'\b(abstract composition|geometric abstraction|suprematist)\b',t): return 'Art contemporain'
    if match(r'\b(monet|van gogh|renoir|cezanne|degas|rembrandt|vermeer|turner|manet|pissarro|sisley|gauguin|courbet|corot|delacroix|goya|rubens|velazquez|botticelli|titian|tiepolo|cassatt|morisot|seurat|signac|henri edmond cross|constable|thomas cole|george inness|bierstadt|theodore rousseau)\b',a): return 'Grands maîtres'
    return None
rows=json.loads(Path('catalogue-public.json').read_text())
selected=[(p, classify(p)) for p in rows]; selected=[(p,c) for p,c in selected if c]
print('Selected',len(selected),Counter(c for p,c in selected),flush=True)
path=Path('catalogue-editorial.json')
old={e['id']:e for e in json.loads(path.read_text())} if path.exists() else {}
modelname='Helsinki-NLP/opus-mt-en-fr'
torch.set_num_threads(2)
tok=MarianTokenizer.from_pretrained(modelname)
model=MarianMTModel.from_pretrained(modelname).eval()
out=[]
# Museum titles are predominantly English; preserve established proper names and originals.
for offset in range(0,len(selected),32):
    batch=selected[offset:offset+32]
    todo=[p for p,c in batch if not (p['id'] in old and old[p['id']].get('original_title')==p['title'] and old[p['id']].get('title_fr'))]
    tr={}
    if todo:
        inputs=tok([p['title'] for p in todo],return_tensors='pt',padding=True,truncation=True,max_length=512)
        with torch.inference_mode(): generated=model.generate(**inputs,num_beams=2,max_new_tokens=128)
        tr={p['id']:v.strip() for p,v in zip(todo,tok.batch_decode(generated,skip_special_tokens=True))}
    for p,c in batch:
        v=tr.get(p['id']) or old.get(p['id'],{}).get('title_fr')
        if v:
            out.append(dict(id=p['id'],title_fr=v,original_title=p['title'],cat=c,translation_status='Traduction automatique à relire'))
    if offset%320==0: print('Translated',len(out),flush=True)
path.write_text(json.dumps(out,ensure_ascii=False),encoding='utf-8')
print('Published editorial records:',len(out),flush=True)
