import re,json,os,glob
from txtlib import txt
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
D=B+'src/www.china-amass.com/'
CAT=B+'src/www.rcscomponents.kiev.ua/datasheets/Amas-cat1.txt'
cards={str(r[0]):r[3] for r in json.load(open(B+'emt_brand_cards.json'))['Amass']}
catL=open(CAT,encoding='utf8').read().split('\n')
def page(pid_):
    f=D+'biao/%s.html'%pid_; s=open(f,encoding='utf8',errors='replace').read()
    t=txt(s); L=[l.strip() for l in t.split('\n')]
    i=[k for k,l in enumerate(L) if l.startswith('产品型号')][0]
    model=L[i].split('：',1)[-1]; name=L[i+1]; desc=L[i+2]
    a=L.index('产品参数') if '产品参数' in L else i+3
    b=L.index('图纸') if '图纸' in L else a+8
    params=[x for x in L[a+1:b] if x and x!='参数']
    specs=[]
    for ln in params:
        for part in re.split(r'\s*\t\s*',ln):
            part=part.strip()
            if not part: continue
            k,_,v=part.partition('：')
            specs.append([k.strip(),v.strip()] if _ else ['',part])
    imgs=[]
    for m in re.finditer(r'<img[^>]+class="middleCenter"[^>]*>',s):
        u=re.search(r'src="([^"]+)"',m.group(0)).group(1)
        if '/public/upload/' in u: imgs.append('https://www.china-amass.com'+u)
    for m in re.finditer(r'<img[^>]+src="(/ueditor/[^"]+)"',s): imgs.append('https://www.china-amass.com'+m.group(1))
    imgs=list(dict.fromkeys(imgs))
    return dict(model=model,name=name,desc=desc,specs=specs,images=imgs,url='https://www.china-amass.com/biao/%s.html'%pid_,raw='save/brands_20261222/src/www.china-amass.com/biao/%s.html'%pid_)
def catalog_block(code):
    """spec block of the catalogue that lists the family name 'code' on a name line after 'Specifications'"""
    out=[]
    for i,l in enumerate(catL):
        if '规格 Specifications' in l:
            nxt=catL[i+1] if i+1<len(catL) else ''
            toks=nxt.replace('名称','').split()
            if code in toks:
                blk=[]
                for x in catL[i+1:i+60]:
                    if x.strip().startswith('名称') and blk and 'Item No' not in x and len(blk)>3: break
                    if re.match(r'\s*(www\.china-amass|\d+\s*$)',x): continue
                    blk.append(re.sub(r'\s+',' ',x).strip())
                blk=[x for x in blk if x]
                return ' / '.join(blk[:60]), i+1
    return None,None
# pid: (page id, page model, catalog family token, why)
P={
'7794013':('165','MR30-F/M','MR30','F'),'7794014':('165','MR30-F/M','MR30','M'),'7793481':('165','MR30-F/M','MR30','kit'),
'7794015':('168','MR60-F/M','MR60','F'),'7794016':('168','MR60-F/M','MR60','M'),
'7794017':('173','MT30-F/M','MT30','kit'),
'7810716':('586','UH30-F.G.Y/M.G.Y','UH30','F'),'7810718':('586','UH30-F.G.Y/M.G.Y','UH30','M'),
'7810719':('589','UH60-F.G.Y/M.G.Y','UH60','F'),'7810723':('589','UH60-F.G.Y/M.G.Y','UH60','M'),
'7798584':('268','XT30U-F/M','XT30U','F'),'7798585':('268','XT30U-F/M','XT30U','M'),'7799713':('268','XT30U-F/M','XT30U','kit'),
'7799814':('267','XT60-F/M','XT60','F'),'7799815':('267','XT60-F/M','XT60','M'),
'7794010':('283','XT60H-F/M','XT60H','F'),'7798591':('283','XT60H-F/M','XT60H','F+cable'),'7794011':('283','XT60H-F/M','XT60H','M'),
'7798592':('283','XT60H-F/M','XT60H','M+cable'),'7810790':('283','XT60H-F/M','XT60H','kit'),'7799710':('283','XT60H-F/M','XT60H','kit+cable'),'7799711':('283','XT60H-F/M','XT60H','kit'),
'7798586':('288','XT60U-F/M','XT60U','F'),'7798587':('288','XT60U-F/M','XT60U','M'),
'7798589':('281','XT60E-M','XT60E','M'),
'7799818':('299','XT90H-F/M','XT90H','F'),'7799819':('299','XT90H-F/M','XT90H','M'),'7799712':('299','XT90H-F/M','XT90H','kit'),
'7798598':('178','AS150-F/M','AS150','kit'),'7798597':('178','AS150-F/M','AS150','kit'),
'7804727':('304','XT150-F/M','XT150','kit'),'7804726':('304','XT150-F/M','XT150','kit'),
}
# non exact: pid: (page id, page model, reason)
NE={
'7799812':('268','XT30U-F/M','our code is plain XT30 (15A/30A AWG18); site and catalogue list XT30U, XT30UD, XT30ULW, XT30PW... but no plain "XT30"'),
'7799813':('268','XT30U-F/M','our code is plain XT30; the site has no plain XT30 page (XT30U is a different variant)'),
'7799816':('299','XT90H-F/M','our code is plain XT90 (90A AWG18); the site has XT90H, XT90E, XT90L, XT90S, XT90PB..., no plain XT90 page'),
'7799817':('299','XT90H-F/M','our code is plain XT90; the site has no plain XT90 page (XT90H is a different variant)'),
'7798588':('281','XT60E-M','page is XT60E-M (male panel plug); our card is XT60E-F (female) which is not on the site'),
'7799708':('175','AM-1015-F/M','Amass "T plug" (T-style 2-pin connector); our name says T-Plug without an Amass code, so AM-1015 is only a probable counterpart'),
'7798593':('175','AM-1015-F/M','Amass "T plug" (T-style 2-pin connector); our name says T-Plug(F) without an Amass code, so AM-1015 is only a probable counterpart'),
'7798594':('175','AM-1015-F/M','Amass "T plug" (T-style 2-pin connector); our name says T-Plug(M) without an Amass code, so AM-1015 is only a probable counterpart'),
}
out={}
for pid,(pg,mod,fam,role) in list(P.items())+[(k,(v[0],v[1],None,'')) for k,v in NE.items()]:
    p=page(pg)
    exact=pid in P
    why=('Product model line on the page "%s"; our code %s is the %s variant of this F/M page'%(p['model'],fam,role)) if exact else NE[pid][2]
    specs=list(p['specs'])
    cat=None
    if exact:
        cat,ln=catalog_block(fam)
        if cat: specs.append(['Catalogue Amas-cat1.pdf, block "规格 Specifications" for %s (pdftotext line %d, lines joined with " / ")'%(fam,ln),cat])
    out[pid]=dict(name=cards[pid],url=p['url'],src='www.china-amass.com',raw=p['raw'],model_on_page=p['model'],exact=exact,why=why,
      row='%s variant of %s'%(role,p['model']) if exact else '',specs=specs if exact else [],kit=[],features=(p['name']+'\n'+p['desc']) if exact else '',images=p['images'] if exact else [],ean='',mpn='')
    if not exact: out[pid]['features']=p['name']+'\n'+p['desc']
json.dump(out,open('/tmp/amass_tmp.json','w'),ensure_ascii=False,indent=1)
print(len(out),sum(1 for v in out.values() if v['exact']))
v=out['7794010']; print(json.dumps(v,ensure_ascii=False)[:1800])
B_=B
json.dump(out,open(B_+'facts/Amass.json','w'),ensure_ascii=False,indent=1)
ne=[p for p,v in out.items() if not v['exact']]; none=[p for p in cards if p not in out]
open(B_+'facts/Amass_summary.txt','w').write('''Amass: cards %d
exact: %d (page model line is the F/M pair of our connector, e.g. XT60H-F/M for XT60H(F), XT60H(M) and the F+M kit cards; role of the card in "row")
not exact: %d (plain XT30 x2 and plain XT90 x2 - only XT30U/XT90H variants exist; XT60E-F - only XT60E-M; T-Plug x3 - only the probable counterpart AM-1015 "T plug", Amass code differs)
none: %d: %s
Sites: www.china-amass.com (direct, Chinese only, kept verbatim; 123 product pages /biao/ /dao/ /guan/ fetched from the series filter lists and indexed by the "product model" line), rcscomponents.kiev.ua Amas-cat1.pdf (spec block of the family added as one row per card).
lcsc.com: search API gives Access Denied from this server, no product-detail URLs known for our models, so not used.
Cards with cable (14AWG 0.1 m) and kit cards (plug+socket): the page describes the bare connector pair; cable length/kit composition comes from our card name only.
EC3/EC5, JST, XT60NE-F, GSM repeater: not Amass catalogue items (not found on the site or in the catalogue).
Pages have no EAN. Specs are the params block of the page (withstand voltage, contact resistance, current, temperature, material).
'''%(len(cards),len(out)-len(ne),len(ne),len(none),'; '.join(cards[p] for p in none)))
print(len(none))
