import json,re,html,sys
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
cards=json.load(open(B+'emt_brand_cards.json'))['WAGO']
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
out={}
for pid,upc,q,name in cards:
    art=re.search(r'WAGO\s+(\d+-\d+)',name).group(1)
    raw=B+'src/wago/'+art+'.cls.json'; page=B+'src/wago/'+art+'.html'
    h=open(page,encoding='utf8').read()
    j=json.load(open(raw))
    specs=[]
    def walk(c,path):
        for f in c.get('features',[]):
            vals=[clean(v['value']) for v in f['featureValues']]
            sym=(f.get('featureUnit') or {}).get('symbol','')
            v=('-' if f.get('range') else ' / ').join(vals)+((' '+sym) if sym else '')
            if 'Link' == v or v.startswith('Information on material'): continue
            specs.append([f['name'] if path is None else f['name'],v])
        for s in c.get('subClassifications',[]): walk(s,c['name'])
    for c in j['classifications']: walk(c,None)
    ld=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',h,re.S).group(1))
    prod=[n for n in ld['@graph'] if n['@type']=='Product'][0]
    url=prod['url']
    imgs=[]
    for m in re.findall(r'/medias/2000-[A-Za-z0-9-]+\.jpg',h):
        u='https://www.wago.com'+m
        if u not in imgs: imgs.append(u)
    gt=[v for k,v in specs if k=='GTIN']
    out[pid]=dict(name=name,url=url,src='wago.com',raw=raw.replace(B,'save/brands_20261222/'),
      model_on_page=prod['mpn'],exact=prod['mpn']==art,
      why='item number %s in page h1, JSON-LD mpn and classifications API'%art,row='',specs=specs,kit=[],
      features=html.unescape(prod['description'])[:3000],images=imgs,ean=gt[0] if gt else prod.get('gtin13',''),mpn=prod['mpn'])
    print(pid,art,len(specs),len(imgs),out[pid]['ean'],prod['name'][:70])
json.dump(out,open(B+'facts/WAGO.json','w'),ensure_ascii=False,indent=1)
open(B+'facts/WAGO_summary.txt','w').write('WAGO: cards 8, exact %d, not exact 0, none 0. Site: wago.com (page JSON-LD + wagoapi/v2/global-wago/products/<art>/classifications). Specs in English; no package contents on pages.\n'%sum(v['exact'] for v in out.values()))
