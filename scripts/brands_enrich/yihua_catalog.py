import re,html,glob,json
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'
def tx(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def load():
    recs=[]
    for f in sorted(glob.glob(B+'botland/p_*.html')):
        h=open(f,encoding='utf8').read()
        t=re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S); t=tx(t.group(1))
        ean=re.findall(r'(?:EAN|GTIN)[^0-9]{0,60}(\d{13})',html.unescape(h))
        url=json.load(open(B+'botland/yihua_urls.json'))[re.findall(r'p_(\d+)',f)[0]]
        recs.append(dict(src='botland.store',title=t,raw=f,url=url,ean=ean[0] if ean else '',extra=''))
    for f in sorted(glob.glob(B+'oomipood/p_*.html')):
        h=open(f,encoding='utf8').read()
        t=re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S); t=tx(t.group(1)) if t else ''
        ld=re.search(r'"@type":"Product".*?"sku":"([^"]*)"',h,re.S)
        sku=ld.group(1) if ld else ''
        ean=re.findall(r'(?:EAN|GTIN|Barcode)[^0-9]{0,60}(\d{12,14})',html.unescape(h))
        slug=f.split('p_')[-1][:-5]
        recs.append(dict(src='oomipood.ee',title=t,raw=f,url='https://www.oomipood.ee/en/product/'+slug,ean=ean[0] if ean else '',extra=sku))
    for f in sorted(glob.glob(B+'makerlab/p*.json')):
        for p in json.load(open(f))['products']:
            if 'yihua' in (p['title']+p['vendor']+p['handle']).lower():
                recs.append(dict(src='makerlab-electronics.com',title=p['title'],raw=f,url='https://makerlab-electronics.com/products/'+p['handle'],ean=(p['variants'][0].get('barcode') or ''),extra=' '.join(v.get('sku') or '' for v in p['variants']),p=p))
    return recs
if __name__=='__main__':
    for r in load(): print(r['src'][:4],r['title'][:90],'|',r['ean'],'|',r['extra'][:30])
