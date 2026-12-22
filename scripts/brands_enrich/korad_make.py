import re,json
from txtlib import txt
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
D=B+'src/www.koradtechnology.com/'
cards={str(r[0]):r[3] for r in json.load(open(B+'emt_brand_cards.json'))['Korad']}
M={'892212':('product/83','KA3005D'),'892216':('product/83','KA3010D'),'900673':('product/83','KA6003D'),'900672':('product/83','KA6005D'),
'900671':('product/84','KD3005D'),'7817106':('product/85','KA3305D'),'7817104':('product/80','KWR102'),'7817105':('product/80','KWR103')}
def table(fn):
    s=open(D+fn+'.html',encoding='utf8').read()
    tb=re.findall(r'<table.*?</table>',s,flags=re.S)[0]
    rows=[]
    for r in re.findall(r'<tr.*?</tr>',tb,flags=re.S):
        cells=[re.sub(r'\s*\n\s*',' ',txt(c)) for c in re.findall(r'<td.*?</td>',r,flags=re.S)]
        rows.append(cells)
    return s,rows
def feat(s):
    i=s.find('p_tabContent'); t=txt(s[i:])
    return t.split('\n')[0]
def head(s):
    i=s.find('<ul class="p_tabContent'); 
    return s
out={}
for pid,(fn,code) in M.items():
    s,rows=table(fn)
    hdr=rows[0]; col=[i for i,c in enumerate(hdr) if code in c.replace(' ','')]
    assert len(col)==1,(code,hdr)
    col=col[0]
    specs=[['Model',hdr[col]]]; group=''
    for r in rows[1:]:
        if len(r)==1:
            group=r[0]
            if group.startswith(('Accessories','Interface','Weight')): specs.append([group,'']) 
            continue
        if len(r)==len(hdr):
            nm=r[0]; v=r[col]
            specs.append([(group+' / '+nm) if group and not group.startswith(('Accessories','Interface','Weight')) else nm, v])
        else:
            specs.append([group,' '.join(r)])
    # collapse single-cell notes under Accessories/Interface/Weight into group rows
    final=[];last=None
    for n,v in specs:
        if v=='' and n.startswith(('Accessories','Interface','Weight')): last=n; continue
        final.append([n,v])
    # re-read notes rows (single-cell) after those groups
    notes=[];grp=None
    for r in rows[1:]:
        if len(r)==1:
            if r[0].startswith(('Accessories','Interface','Weight')): grp=r[0]; continue
            if grp: notes.append([grp,r[0].replace('\xa0',' ').strip()])
        elif len(r)==2 and grp and r[0].startswith(('Accessories','Interface','Weight')): pass
    final+= notes
    j0=s.find('Online inquiry'); full=txt(s).split('\n')
    a=[k for k,l in enumerate(full) if l.strip()=='Online inquiry'][0]
    hl=[l.strip() for l in full[a-5:a] if l.strip()]
    para=[l.strip() for l in full[a:] if len(l.strip())>150][0]
    features=(' | '.join(hl)+'\n'+para)[:3000]
    final=[x for x in final]
    fx=[]
    for n,v in final:
        if n.endswith('/ ') and fx: fx[-1][1]+=' '+v
        else: fx.append([n,v])
    final=fx
    heading=re.search(r'<h\d[^>]*>\s*(.*?)\s*</h\d>',s[s.find('Online inquiry')-6000:s.find('Online inquiry')],flags=re.S)
    bullets=[]
    j=s.find('Online inquiry'); seg=txt(s[j-2500:j]).split('\n')
    main=re.findall(r'lazy="([^"]+)"',s)
    main=list(dict.fromkeys(main))
    kit=[]
    for n,v in final:
        if n.startswith('Accessories') :
            if code in v: kit.append(v.strip())
    out[pid]={'name':cards[pid],'url':'https://www.koradtechnology.com/%s.html'%fn,'src':'www.koradtechnology.com','raw':'save/brands_20261222/src/www.koradtechnology.com/%s.html'%fn,
      'model_on_page':hdr[col],'exact':True,'why':'Model %s is a column header of the series model table; specs taken from that column only'%code,
      'row':'column "%s" of the series table'%hdr[col],'specs':final,'kit':kit,'features':features,'images':main,'ean':'','mpn':''}
json.dump(out,open('/tmp/korad_tmp.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(out['892216'],ensure_ascii=False,indent=0)[:3500])

# fix KWR kit
for pid in ('7817104','7817105'):
    out[pid]['kit']=[v for n,v in out[pid]['specs'] if n=='Accessories']
    out[pid]['why']+='; accessories line has no model codes (single list for the series)'
for pid in out:
    out[pid]['why']+='; images are the series gallery of the page, not model-specific'
# U202/U203: spec table is an image on the series page
s=open(D+'ProductDetail/2.html',encoding='utf8').read()
full=txt(s).split('\n'); a=[k for k,l in enumerate(full) if l.strip()=='Online inquiry'][0]
hl=[l.strip() for l in full[a-7:a] if l.strip()]
para=[l.strip() for l in full[a:] if len(l.strip())>150][0]
imgf='https://omo-oss-image.thefastimg.com/portal-saas/pg2026020217270081785/cms/image/8a18ebc3-e466-4349-b22a-bf1d72529286.png'
common=[['Load Regulation / Voltage','<=0.01%+2mV'.replace('<=','≤')],['Setup Resolution / Voltage','10mV'],['Setup Resolution / Current','1mA'],
 ['Temp. Coefficient / Voltage','≤150ppm'],['Temp. Coefficient / Current','≤150ppm'],['Read Back Resolution / Voltage','10mV'],
 ['Read Back Temp. Coefficient / Voltage','≤150ppm'],['Read Back Temp. Coefficient / Current','≤150ppm'],['Line Regulation / Voltage','≤0.01%+3mV']]
def u(model,v,i,lcur,linecur,acc_v,acc_i,rip_i):
    return [['Model',model],['Voltage',v],['Current',i],['Load Regulation / Voltage','≤0.01%+2mV'],['Load Regulation / Current',lcur],
     ['Line Regulation / Voltage','≤0.01%+3mV'],['Line Regulation / Current',linecur],['Setup Resolution / Voltage','10mV'],['Setup Resolution / Current','1mA'],
     ['Setup Accuracy(25℃+-5℃) / Voltage',acc_v],['Setup Accuracy(25℃+-5℃) / Current',acc_i],['Ripple(20-20M) / Voltage','≤20mVrms'],['Ripple(20-20M) / Current','≤10mArms'],
     ['Temp. Coefficient / Voltage','≤150ppm'],['Temp. Coefficient / Current','≤150ppm'],['Read Back Resolution / Voltage','10mV'],['Read Back Resolution / Current','1mA; C≤0.5A: 0.1mA'],
     ['Read Back Temp. Coefficient / Voltage','≤150ppm'],['Read Back Temp. Coefficient / Current','≤150ppm'],
     ['Weight and Dimension','U202, U203, U205 & U206 : 95mm(W)*177(H)*252mm(D)'],['Weight and Dimension','U202: 1.8kgs, U203: 2.1kgs, U205: 1.8kgs & U206: 2.1kgs']]
mk=lambda pid,code,sp: out.__setitem__(pid,{'name':cards[pid],'url':'https://www.koradtechnology.com/ProductDetail/2.html','src':'www.koradtechnology.com',
 'raw':'save/brands_20261222/src/www.koradtechnology.com/ProductDetail/2.html','model_on_page':code,'exact':True,
 'why':'U200 series page; the spec table is a PNG image on the page (saved in src/omo-oss-image.thefastimg.com/.../8a18ebc3-e466-4349-b22a-bf1d72529286.png) with columns U202/U203/U205/U206; values below transcribed by eye from the image column %s; page text has no model table'%code,
 'row':'column "%s" of the spec image'%code,'specs':sp,'kit':[],'features':(' | '.join(hl)+'\n'+para)[:3000],'images':[imgf],'ean':'','mpn':''})
mk('7817102','U202',u('U202','0-30V','0-5A','≤0.1%+2mA','≤0.1%+3mA','≤0.5%+10mV','≤0.5%+5mA',''))
mk('7817103','U203',u('U203','0-30V','0-10A','≤0.1%+5mA','≤0.1%+5mA','≤0.5%+10mV','≤0.5%+10mA',''))
g=list(dict.fromkeys(re.findall(r'lazy="([^"]+)"',s)))
for p in ('7817102','7817103'): out[p]['images']=g
json.dump(out,open(B+'facts/Korad.json','w'),ensure_ascii=False,indent=1)
open(B+'facts/Korad_summary.txt','w').write('''Korad: cards 10, exact 10, not exact 0, none 0.
Site: www.koradtechnology.com (direct; curl_cffi). Series pages product/83 (KA), 84 (KD), 85 (KA3300), 80 (KWR100), ProductDetail/2 (U200).
Each spec is the column of our model in the series model table (header cell lists D and P variants; our card is the D version = no interface, accessories line for D only).
U202/U203: the series page has the spec table only as a PNG image; values were transcribed by eye from the image (listed in why). Page text carries no model names for the U200 series.
Images are series gallery images (not model-specific). No EAN/MPN on the pages. Raw images host omo-oss-image.thefastimg.com refuses curl_cffi (status 567), plain curl with Referer works.
''')
