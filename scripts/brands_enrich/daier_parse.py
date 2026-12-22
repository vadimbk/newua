import re, json, glob, html, os
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def parse_ev(path):
    h=open(path,encoding='utf8',errors='replace').read()
    m=re.search(r'<h1 class="productView-title">(.*?)</h1>',h,re.S)
    if not m: return None
    d={'file':path,'title':clean(m.group(1))}
    slug=os.path.basename(path)[2:-5]; d['url']='https://evelta.com/'+slug+'/'
    m=re.search(r'SKU:\s*</?[^>]*>?\s*([^<\s][^<]*)',h); 
    d['sku']=(re.search(r'data-product-sku[^>]*>\s*([^<]+)<',h) or [None,''])[1].strip()
    d['mpn']=(re.search(r'data-product-mpn[^>]*>\s*([^<]+)<',h) or [None,''])[1].strip()
    d['specs']=[[clean(a),clean(b)] for a,b in re.findall(r'productView-table-header">(.*?)</div>\s*<div class="productView-table-data">(.*?)</div>',h,re.S)]
    d['brand']=next((v for k,v in d['specs'] if k.rstrip(':')=='Brand'),'')
    i=h.find('id="productDescription"'); seg=h[i:] if i>0 else ''
    j=seg.find('product_below_description"'); seg=seg[:j] if j>0 else seg
    w=seg.find('Warranty Information'); rest=seg[w:] if w>0 else seg
    k=re.search(r'>\s*Description\s*<',rest)
    desc=rest[k.end():] if k else ''
    d['desc_html']=desc
    d['desc']=clean(re.sub(r'<(?:li|p|div|br|h\d)[^>]*>','\n',desc)).replace(' \n ','\n')
    d['ds']=re.findall(r'href="([^"]*datasheets[^"]*)"',seg)
    imgs=[]
    for u in re.findall(r'data-image-gallery-zoom-image-url="([^"]+)"',h): 
        if u not in imgs: imgs.append(u)
    if not imgs:
        for u in re.findall(r'(https://cdn11\.bigcommerce\.com/[^"\s]+/1280x1280/[^"\s]+)',h):
            if u not in imgs: imgs.append(u)
    d['images']=imgs
    return d
def parse_rcs(path):
    h=open(path,encoding='utf8',errors='replace').read()
    m=re.search(r'<h1 class="main-product__title">(.*?)</h1>',h,re.S)
    if not m: return None
    d={'file':path,'title':clean(m.group(1))}
    c=re.search(r'<meta property="og:url" content="([^"]+)"',h)
    d['url']=c.group(1) if c else 'https://www.rcscomponents.kiev.ua/product/'+os.path.basename(path)[2:]
    j=h.find('main-product-description'); e=h.find('main-product-stock',j)
    seg=h[j:e if e>0 else j+8000]
    seg=re.sub(r'<script.*?</script>','',seg,flags=re.S)
    specs=[]
    for a_,b_ in re.findall(r'<b>([^<]{1,60})</b>\s*:\s*(.*?)(?=<br\s*/?>|</span>|</div>|$)',seg,re.S):
        a_=clean(a_); b_=clean(b_)
        if a_ and b_ and a_ not in('Код товару',): specs.append([a_,b_])
    d['specs']=specs
    d['brand']=next((v for k,v in specs if k=='Виробник'),'')
    d['ds']=sorted(set(re.findall(r'href="(/?datasheets/[^"]+\.pdf)"',h)))
    imgs=[]
    for u in re.findall(r'(?:og:image" content="|src=")((?:https://www\.rcscomponents\.kiev\.ua)?/img/[^"]+)"',h):
        if u.startswith('/'): u='https://www.rcscomponents.kiev.ua'+u
        if u not in imgs: imgs.append(u)
    d['images']=imgs
    return d
if __name__=='__main__':
    ev=[x for x in map(parse_ev,sorted(glob.glob(B+'evelta/p_*.html'))) if x]
    rc=[x for x in map(parse_rcs,sorted(glob.glob(B+'rcs/p_*.html'))) if x]
    json.dump(ev,open(B+'evelta/parsed.json','w'),indent=0,ensure_ascii=False)
    json.dump(rc,open(B+'rcs/parsed.json','w'),indent=0,ensure_ascii=False)
    print(len(ev),len(rc))
    print(json.dumps(ev[0],ensure_ascii=False)[:1500]); print(json.dumps(rc[0],ensure_ascii=False)[:1500])
