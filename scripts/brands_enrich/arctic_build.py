import json,re,html
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
cards=json.load(open(B+'emt_brand_cards.json'))['Arctic']
# (series, grams) -> code ; cleaner "without"
codes={('MX-4',20):'00001B',('MX-4',2):'00007B',('MX-4',8):'00008B',('MX-4',45):'00024A',('MX-4',4):'00002B',
 ('MX-6',2):'00079A',('MX-6',4):'00080A',('MX-6',8):'00081A',('MX-7',2):'00089A',('MX-7',4):'00090A',('MX-7',8):'00091A'}
def txt(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
out={}
for pid,upc,q,name in cards:
    ser=re.search(r'MX-\d',name).group(0)
    g=int(re.search(r'(\d+)\s*гр?',name).group(1))
    c='ACTCP'+codes[(ser,g)]
    h=open(B+'src/arctic/%s.html'%c,encoding='utf8').read()
    url=re.search(r'rel="canonical" href="([^"]*)"',h).group(1)
    labels={m.group(2):m.group(1) for m in re.finditer(r'<label[^>]*title="([^"]*)"[^>]*for="([0-9a-f]{32}-[0-9a-f]{32})"',h)}
    sel=[labels.get(m.group(1)) for m in re.finditer(r'<input type="radio"[^>]*?id="([^"]+)"[^>]*?>',h,re.S) if 'checked' in m.group(0)]
    specs=[]
    i=h.find('id="technical-data"'); t=h[i:i+4000]
    for a,b in re.findall(r'<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>',t,re.S):
        a,b=txt(a),txt(b)
        if b=='FAQ': b='not stated (page links to FAQ: Arctic does not publish thermal conductivity values)'
        specs.append([a,b])
    i=h.find('id="spec1"'); t=h[i:i+1500]
    for s in re.findall(r'<li>\s*(.*?)\s*</li>',t,re.S):
        k,_,v=txt(s).partition(':'); specs.append(['Packaging '+k.strip(),v.strip()])
    specs.append(['Variant',', '.join(x for x in sel if x)])
    ean=re.search(r'EAN:\s*(\d+)',h).group(1); upcc=re.search(r'UPC:\s*(\d+)',h).group(1)
    specs+= [['EAN',ean],['UPC',upcc]]
    imgs=[]
    for u in re.findall(r'data-full-image="([^"]+)"',h):
        if u not in imgs: imgs.append(u)
    # description paragraphs: headline + text blocks after variant chooser
    p=re.search(r'<title>',h)
    body=re.sub(r'<script.*?</script>|<style.*?</style>','',h,flags=re.S)
    k=body.find('Choose variant'); e=body.find('Awards',k)
    feat=txt(re.sub(r'</(p|h\d|div|li)>','\n',body[k:e])) if k>0 and e>0 else ''
    feat=re.sub(r'Choose variant.*?Technical specifications & manual','',feat)
    ok=int(re.search(r'(\d+)',sel[0]).group(1))==g
    why='page %s: series %s, variant %s g (%s MX Cleaner), EAN %s'%(c,ser,sel[0].replace(' g','').strip(),sel[1].lower() if len(sel)>1 else '',ean)
    if '2019' in name: why+='; our name says "2019 Edition", the page does not mention an edition (current MX-4 of this ACTCP code), weight and series match'
    out[pid]=dict(name=name,url=url,src='arctic.de',raw='save/brands_20261222/src/arctic/%s.html'%c,model_on_page='%s %s g (%s)'%(ser,g,c),
      exact=ok and (sel[1].lower()=='without'),why=why,row=c,specs=specs,kit=[],features=feat[:3000],images=imgs,ean=ean,mpn=c)
    print(pid,c,sel,ean,len(imgs),out[pid]['exact'])
json.dump(out,open(B+'facts/Arctic.json','w'),ensure_ascii=False,indent=1)
open(B+'facts/Arctic_summary.txt','w').write('Arctic: cards 13, exact %d, not exact %d, none 0. Site arctic.de (EN). Thermal conductivity is not published by the maker (page links an FAQ); our names quote 8.5/7.5/6.17 W/mK from elsewhere. 2019 Edition cards mapped to the same ACTCP code as the plain MX-4 of that weight (edition not stated on the page).\n'%(sum(v['exact'] for v in out.values()),sum(not v['exact'] for v in out.values())))
