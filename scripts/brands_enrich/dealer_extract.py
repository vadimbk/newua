import re,html,json
def tx(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def lines(s):
    s=re.sub(r'(?i)<br\s*/?>|</p>|</li>|</tr>|</div>|</h\d>','\n',s)
    return [tx(l) for l in html.unescape(s).split('\n') if tx(l)]
def kv(ls):
    out=[]
    for l in ls:
        m=re.match(r'^([A-Za-z][^:]{1,60}?)\s*:\s*(\S.*)$',l)
        if m and len(m.group(2))<300: out.append([m.group(1).strip(),m.group(2).strip()])
    return out
def makerlab(rec):
    p=rec['p']; ls=lines(p['body_html'])
    return dict(specs=kv(ls),kit=[l for l in ls if re.match(r'(?i)^\d+\s*x\s',l)],features=' '.join(ls)[:3000],
      images=[i['src'].split('?')[0] for i in p['images']],ean=(p['variants'][0].get('barcode') or ''),mpn=' '.join(v.get('sku') or '' for v in p['variants']).strip())
def botland(rec):
    h=open(rec['raw'],encoding='utf8').read()
    i=h.find('id="product_tab_description"'); j=h.find('role="tabpanel"',i+40)
    seg=h[i:j] if j>0 else h[i:i+40000]
    seg=seg[seg.find('>')+1:]
    # cut at the next tab pane start
    k=seg.find('id="product_tab_'); 
    ls=lines(re.sub(r'<script.*?</script>|<style.*?</style>','',seg,flags=re.S))
    specs=kv(ls)
    imgs=[]
    for u in re.findall(r'https://cdn\d\.botland\.store/\d+-large_default/[^"\' ]+',h)+re.findall(r'href="(https://cdn\d\.botland\.store/img/art/inne/[^"]+\.jpg)"',seg):
        if u not in imgs: imgs.append(u)
    return dict(specs=specs,kit=[],features=' '.join(ls)[:3000],images=imgs,ean=rec['ean'],mpn='')
def oomipood(rec):
    h=open(rec['raw'],encoding='utf8').read()
    i=h.find('id="tab-tech"'); sec=h[i:i+4000]; sec=sec.split('</div>')[0]
    specs=[[tx(a).rstrip(':'),tx(b)] for a,b in re.findall(r'<b>(.*?)</b>\s*([^<]*)',sec) if tx(b)]
    k=h.find('id="tab-description"')+len('id="tab-description">'); feat=tx(h[k:i if i>k else k+4000])[:3000]
    imgs=[]
    for u in re.findall(r'https://www\.oomipood\.ee/image/catalog/[^"\' ]+',h):
        if u not in imgs: imgs.append(u)
    return dict(specs=specs,kit=[],features=feat,images=imgs,ean=rec['ean'],mpn=rec['extra'])
EX={'makerlab-electronics.com':makerlab,'botland.store':botland,'oomipood.ee':oomipood}
