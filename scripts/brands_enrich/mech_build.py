import sys,json,re,html
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from dealer_extract import lines,kv,tx
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
cards={r[0]:r[3] for r in json.load(open(B+'emt_brand_cards.json'))['Mechanic']}
rest=set(open(B+'match/Mechanic_rest.txt').read().split())
DF={p['handle']:p for p in json.load(open('/tmp/claude-33/s/325420260243/scratchpad/dfx_mech.json'))}
def dfx(handle,rowkey):
    p=DF[[h for h in DF if h.startswith(handle)][0]]
    ls=lines(p['body_html'])
    row=''; img=None
    if rowkey:
        for v in p['variants']:
            if rowkey.lower() in v['title'].lower(): row=v['title']; img=v.get('featured_image') and v['featured_image'].get('src'); iid=v.get('image_id'); break
        else: raise SystemExit('no variant %s in %s'%(rowkey,handle))
    images=[i['src'].split('?')[0] for i in p['images']]
    if rowkey and v.get('image_id'):
        vi=[i['src'].split('?')[0] for i in p['images'] if i['id']==v['image_id']]
        if vi: images=vi+[x for x in images if x not in vi]
    kit=[l for l in ls if re.match(r'(?i)^(package|packing|kit)\b',l)]
    return dict(url='https://www.diyfixtool.com/products/'+p['handle'],src='diyfixtool.com',raw='save/brands_20261222/src/diyfixtool.json',model_on_page=p['title'],
      row=row,specs=kv(ls),kit=kit,features=' '.join(ls)[:3000],images=images,ean='',mpn=(p['variants'][0].get('sku') or ''))
def shop(path,url,src):
    h=open(B+'src/'+path,encoding='utf8').read()
    title=tx(re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S).group(1))
    imgs=[]
    ld=re.findall(r'"@type":\s*"Product".*?(?=</script>)',h,re.S)
    desc=''; sku=''
    for l in ld:
        m=re.search(r'"description":\s*"((?:[^"\\]|\\.)*)"',l); 
        if m: desc=json.loads('"'+m.group(1)+'"')
        m=re.search(r'"sku":\s*"([^"]*)"',l); sku=m.group(1) if m else ''
        for u in re.findall(r'https://[^"\s]+\.(?:jpg|png|webp)[^"\s]*',l):
            if u not in imgs: imgs.append(u)
    if src=='mobilesentrix.co.uk':
        t=tx(re.sub(r'<script.*?</script>|<style.*?</style>','',h,flags=re.S))
        i=t.find('Product Description'); j=t.find('Do you want to add this?')
        if i>0 and j>i: desc=t[i+len('Product Description'):j].strip()
    ls=[desc]
    return dict(url=url,src=src,raw='save/brands_20261222/src/'+path,model_on_page=title,row='',specs=kv(lines(desc.replace('. ','.\n'))),kit=[],features=desc[:3000],images=imgs,ean='',mpn=sku)

T,F=True,False
def rec(kind,*a): return (kind,)+a
MS='mobilesentrix.co.uk'
A={}
# diyfixtool: pid -> (handle prefix, variant key, exact, why)
def D(pid,h,row,ex,why): A[pid]=('df',h,row,ex,why)
D('7806428','mechanic-861dw-max-1000w','220V',T,'page title "861DW Max 1000W", 100-500 C, 220V variant; the "+" of our name is not written on the page')
D('7806417','mechanic-mini-td-five-mx','Mini TD Mx',T,'variant "Mini TD Mx" of the Mini Mx / Mini TD Mx / Five MX family page')
D('7806416','mechanic-mini-td-five-mx','Mini-MX',T,'variant "Mini-MX" of the family page')
D('7806407','mechanic-f-power-6-6s-6p','F-Power 6 40W / 220V',T,'variant "F-Power 6 40W / 220V EU Plug"')
D('7806436','mechanic-361-se-se-7-inch','361 SE+ / 220V',T,'family page title "361 SE/SE+ 7-inch LCD Screen Rotary Heating Separator"; plain SE vs SE+ is not distinguished on the page')
D('7811016','mechanic-elite-one-phone','220V',T,'variant "Elite One+ / 220V EU Plug"')
D('7811013','mechanic-power-pcb-boot-cable','POWER PCB',T,'variant "Mechanic POWER PCB Cable"')
D('7811014','mechanic-power-pcb-boot-cable','POWER FPC',T,'variant "Mechanic POWER FPC Cable" of the same page')
D('7805985','mechanic-ws-one-spot','WS ONE',T,'page title "WS One spot welding and burning machine"')
D('7810660','mechanic-m6-rotatable','M6+',F,'page sells "M6+ 360 Rotating Microscope Swing Arm"; our card is M6 (no plus), not stated on the page')
D('7810664','mechanic-r7-phone-frame','R7 Transparent',F,'page has R7 transparent and black glue; our card is white (белый), colour not on the page')
D('7810638','mechanic-rma-uv10','',F,'page is RMA-UV10 10cc BGA flux paste; our card is MCN-UV10 halogen-free, code differs')
D('7806474','mechanic-ot-series','OT-SK',T,'variant "OT-SK Tip" of the OT series T12 tips page')
for pid,w in [('7810691','0.028'),('7810692','0.03mm'),('7810693','0.035'),('7810694','0.04'),('7810695','0.05'),('7810696','0.06'),('7810697','0.08'),('7810698','0.1mm')]:
    D(pid,'mechanic-itough-x-tough',w,T,'variant "%s / iTough X Cutting Wire (200m)"'%w.replace('mm',''))
for pid,w in [('7810700','1.2mm'),('7810699','1.5mm'),('7810703','0.8mm'),('7810701','Inner Hex'),('7810702','0.6mm'),('7810704','T2 Torx')]:
    pass
mortar={'7810700':'Mortar SE / 1.2mm','7810699':'Mortar SE / 1.5mm','7810703':'Mortar SE / 0.8mm','7810701':'Mortar SE / 2.5mm','7810702':'Mortar SE / 0.6mm','7810704':'Mortar SE / T2'}
for pid,w in mortar.items(): D(pid,'mechanic-mortar-se-plus-pro',w,T,'variant "%s" of the Mortar SE/Plus/Air/Pro page'%w)
# shops
def S(pid,path,url,src,ex,why): A[pid]=('shop',path,url,src,ex,why)
S('7806526','fixshop/p_mechanic-p09-aluminum-tube-for-solder-paste.html','https://www.fixshop.eu/tools-soldering-tools/mechanic-p09-aluminum-tube-for-solder-paste/','fixshop.eu',T,'page title "Mechanic P09 Aluminum Tube for Solder Paste" (fixshop images are watermarked)')
S('7810608','mobilesentrix/p_soldering-tip-refresher-s3-12g-mechanic.html','https://www.mobilesentrix.co.uk/soldering-tip-refresher-s3-12g-mechanic',MS,T,'page "Soldering Tip Refresher S3 12g (Mechanic)"')
S('7806540','mobilesentrix/p_mechanic-multi-purpose-adhesive-t9000-15ml.html','https://www.mobilesentrix.co.uk/mechanic-multi-purpose-adhesive-t9000-15ml',MS,T,'page "Multi-Purpose Glue Adhesive T9000 15ml (Mechanic)"')
S('7817125','mobilesentrix/p_mechanic-flux-paste-223-10cc.html','https://www.mobilesentrix.co.uk/mechanic-flux-paste-223-10cc',MS,T,'page "Solder Flux Paste 10cc 223 (Mechanic)"')
S('7810645','mobilesentrix/p_mechanic-flux-paste-223-10cc.html','https://www.mobilesentrix.co.uk/mechanic-flux-paste-223-10cc',MS,F,'flux 223 10cc matches, but the kit with the aluminium pusher P09 is not described on the page')
S('7810646','mobilesentrix/p_559-highly-reactive-flux-paste-10cc-mechanic.html','https://www.mobilesentrix.co.uk/559-highly-reactive-flux-paste-10cc-mechanic',MS,F,'flux 559 10cc matches, but the kit with the aluminium pusher P09 is not described on the page')
S('7806492','mobilesentrix/p_mechanic-flux-paste-559-100g-blue-bottle.html','https://www.mobilesentrix.co.uk/mechanic-flux-paste-559-100g-blue-bottle',MS,T,'page "Solder Flux Paste Blue Bottle 100g (559)"; page says bottle, our card says jar (банка)')
S('7810627','mobilesentrix/p_mechanic-rohs-high-temperature-lead-free-solder-paste-v30-cs305-20g-217.html','https://www.mobilesentrix.co.uk/mechanic-rohs-high-temperature-lead-free-solder-paste-v30-cs305-20g-217',MS,F,'same weight (20g) and 217 C, but the code is V30-CS305, ours is V3S35; equivalence not stated')
S('7810613','mobilesentrix/p_mechanic-rohs-low-temperature-lead-free-solder-paste-v40-bs458-40g.html','https://www.mobilesentrix.co.uk/mechanic-rohs-low-temperature-lead-free-solder-paste-v40-bs458-40g',MS,F,'same weight (40g), low temperature; the code is V40-BS458, ours is V8B46; equivalence not stated')
out={}
for pid,a in A.items():
    assert pid in rest,pid
    if a[0]=='df':
        d=dfx(a[1],a[2]); ex,why=a[3],a[4]
    else:
        d=shop(a[1],a[2],a[3]); ex,why=a[4],a[5]
    d.update(name=cards[pid],exact=ex,why=why)
    out[pid]=d
json.dump(out,open(B+'facts/Mechanic_dealers.json','w'),ensure_ascii=False,indent=1)
none=sorted(p for p in rest if p not in out)
ne=sum(1 for v in out.values() if not v['exact'])
srcs={}
for v in out.values(): srcs[v['src']]=srcs.get(v['src'],0)+1
open(B+'facts/Mechanic_dealers_summary.txt','w').write('Mechanic dealers: cards in Mechanic_rest.txt %d; with a page %d (exact %d, not exact %d); none %d.\nSources by primary page: %s\nCrawled: diyfixtool.json (local, re-matched for the rest cards), mobilesentrix.co.uk (133-item "mechanic" search, pages saved), fixshop.eu (30 mechanic products), nbclab.com (search unrelated, only sonic cleaners). mechanicfix.com: Cloudflare challenge also with curl_cffi chrome impersonation direct and via PROXY1, RPROXY1, PROXYPL (403 each).\nProblems: diyfixtool text is seller English, specs only inside prose; family pages hold several models, row = variant title; fixshop images are watermarked. Code mappings V3S35/V8B46 vs V30-CS305/V40-BS458 are guesses, so exact=false.\nNone (no page found): %s\n'%(len(rest),len(out),len(out)-ne,ne,len(none),srcs,' '.join(none)))
print(len(out),ne,len(none))
