import re,json,os
from txtlib import txt
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
D=B+'src/www.halnziye.com/'
cards={str(r[0]):r[3] for r in json.load(open(B+'emt_brand_cards.json'))['Halnziye']}
def page(pg):
    f=D+pg+'.html'; s=open(f,encoding='utf8',errors='replace').read()
    t=txt(s); L=[l.strip() for l in t.split('\n') if l.strip()]
    i=[k for k,l in enumerate(L) if l.startswith('型号：')][0]
    title=L[i-2] if not L[i-2].startswith('返回') else L[i-1]
    # title line is the product heading just before the 1-line summary
    h=[k for k,l in enumerate(L[:i]) if l=='返回列表'][-1]
    title=L[h+1]
    summ=[]
    j=i
    while j<len(L) and not L[j].startswith('订购热线') and not L[j].startswith('方案详情'):
        k,_,v=L[j].partition('：')
        if _: summ.append([k,v])
        j+=1
    # product details
    try: pd=L.index('产品详情',j)
    except ValueError: pd=j
    try: pp=L.index('产品参数',pd)
    except ValueError: pp=pd
    end=[k for k,l in enumerate(L) if l.startswith('上一款')]
    end=end[0] if end else len(L)
    desc=L[pd+1:pp]
    params=[]
    blk=L[pp+1:end]
    feat_rest=[]
    in_tab=True
    for l in blk:
        if '\t' in l:
            cells=[c.strip() for c in l.split('\t') if c.strip()]
            if cells and cells[0]!='项目' and len(cells)>=2: params.append([cells[0],' '.join(cells[1:])])
        else:
            feat_rest.append(l)
    imgs=[]
    for m in re.finditer(r'<img src="(/uploads/[^"]+)" alt="([^"]*)"',s):
        if m.group(2)==title: imgs.append('https://www.halnziye.com'+m.group(1))
    imgs=list(dict.fromkeys(imgs))
    specs=[[k,v] for k,v in summ if k not in ('品牌',) or True]+[['产品参数 / '+k,v] for k,v in params]
    features='\n'.join(desc+feat_rest)[:3000]
    return dict(title=title,model=dict(summ).get('型号',''),specs=specs,features=features,images=imgs,pack=dict(summ).get('包装',''),url='https://www.halnziye.com/%s.html'%pg,raw='save/brands_20261222/src/www.halnziye.com/%s.html'%pg)
# pid: (page, why)
EX={
'901700':('HY910daorejiao/1187','page HY910-ST5G "HY910导热硅胶5g铝管装" (5 g aluminium tube); our card HY910 5 g tube'),
'901701':('HY910daorejiao/1186','page HY910-ST10G "HY910导热胶10g铝管包装" (10 g tube)'),
'7792552':('HYPxilie/452','page title "HY-P13 0.5g 13.4 W/mK ... 吸塑吊卡" (blister card)'),
'7792553':('HYPxilie/1073','page HYP13-OP2G "HY-P13 2g 13.4 W/mK" (2 g, bag)'),
'7792555':('HYPxilie/449','page "HY-P15 1g 15.2 W/mK" HY-P15-1g'),
'7792557':('HYPxilie/457','page HY-P16-TU1g "HY-P16 ... 1g注射器盒装", 16.1 W/mk'),
'7792568':('HY500xilie/869','page HY510-OP2G "HY510 灰色散热膏2g OPP袋装" (2 g, syringe + spatula in a bag)'),
'7792569':('HY500xilie/230','page HY510-TU5g "HY510 5ml针管装" (model code states 5g; title says 5 ml)'),
'7792570':('HY500xilie/171','page HY530-TU10 "HY530 短针管装灰色导热膏" 1 g short syringe, 2.5 W/m-k'),
'7792571':('HY600xilie/262','page "HY610 1g 长针管吊卡 3.05w/m-k 金色" (1 g)'),
'7792572':('HY600xilie/270','page HY610-TU3g "HY610 3ml针管装" (code states 3g; title says 3 ml)'),
'7792573':('HY600xilie/693','page HY610-TU5g "HY610 5ml针管装" (code states 5g; title says 5 ml)'),
'898183':('HY700xilie/285','page HY710-TU5g "HY710 5ml针管装银色导热膏" (code states 5g); our "pack of 20" is our packaging'),
'7792565':('HY700xilie/871','page HY710-OP2G "HY710 银色导热硅脂2g OPP袋装" (2 g)'),
'898184':('HY700xilie/284','page HY710-TU20g "HY710 20ml针管装含银导热膏" (code states 20g)'),
'7792564':('HY700xilie/279','page HY710-TU10 "HY710 1g 短针管装银色导热膏" (1 g); pages 278 and 694 are 1 g hang-card variants of the same grease'),
'7792560':('HY880xilie/1306','page HY883-TU5g "HY883 5g 针管包装 6.5w/m-k"'),
'7792558':('HY880xilie/346','page HY883-TU1.5g "HY883 1.5g 短针管吸塑包装 6.5w/m-k"'),
'7792559':('HY880xilie/689','page HY883-TU3g "HY883 3g 针管包装 6.5w/m-k"'),
'898188':('HY880xilie/329','page HY880-TU5g "HY880 5mL针管装" (code states 5g; title says 5 ml)'),
'898181':('HY400xilie/855','page HY410-TU10A "HY410 1g 针管包装导热膏" 1.42 w/m-k'),
'7792566':('HY400xilie/855','page HY410-TU10A "HY410 1g 针管包装导热膏" 1.42 w/m-k (same variant as card 898181)'),
'7792561':('HY810xilie/312','page HY810-TU10 "HY810 短针管装灰色导热膏" 1 g short syringe (package field "1g 短针管")'),
'7792562':('HY810xilie/872','page HY810-OP2G "HY810 灰色纳米导热膏导热硅脂 2g袋装" (2 g)'),
'898202':('HY100xilieguijiaodian/332','page HY100303010 "HY100导热硅胶垫 30*30*1.0mm"'),
}
NE={
'7792554':('HYPxilie/450','our name says HY-P13 2 g 14.6 W/mK; the site has HY-P13 2 g at 13.4 W/mK (page 1073) and 14.6 W/mK only for HY-P14 2 g (this page, HYP14-OP2g); code mismatch, so not matched'),
'7792567':('HY500xilie/251','no HY510 1 g page on the site (HY510 variants: 2 g bag, 3/5/20 ml syringes, 25 g, 100 g, 500 g, 1 kg, mini pack, thin syringe); this is the HY500 series overview'),
'7792574':('HY600xilie/277','no HY610 8 g page (HY610: 1 g card, 2 g bag, 3/5/20 ml, 10 ml jar, 25 g, 500 g, 1 kg); this is the HY600 series overview'),
'7792563':('HY700xilie/289','page HY710-CN10 "HY710 10ml罐装银色导热膏" package "小罐子装10~20克": jar of 10-20 g / 10 ml, weight of our 10 g not stated exactly'),
'898182':('HY700xilie/292','no 100 g HY700 jar page; HY700 series overview page (3.17 - 3.925 W/m-k), our code HY700 is a series name'),
'898185':('HY810xilie/310','page HY810-CN10 "HY810 10ml罐装灰色导热膏" package "小罐子装10~30克": 10 ml / 10-30 g jar, our 10 g not stated exactly'),
'898186':('HY810xilie/753','page HY810-TU20B "HY810 20mL针管装" package "大针管装20~30克": 20 ml syringe, our 30 g syringe not stated'),
'898187':('HY880xilie/339','page HY880-TU10 "HY880 短针管装灰色导热膏" short syringe, weight not stated on this page (1 g only for the same code in other series), so not matched'),
'898189':('HY880xilie/344','no HY880 10 g jar page; HY880 series overview'),
'898190':('HY880xilie/766','page HY880-TU20B "HY880 20mL针管装" package "大针管装20~30克": 20 ml / 20-30 g syringe, our 20 g not stated exactly'),
}
for pid in ['7792548','7792549','7792550','7792551','898199','898200','898201','7792546','7792547']:
    NE[pid]=('HY100xilieguijiaodian/342','HY100 thermal pad series page (thickness 0.5 ~ 5 mm, "HY100 系列硅胶垫"); the site has size-specific pages only for 30x30x1.0 (HY100303010), 30x300x1.0, 25x25x2.0 and 50x50x2.5 mm, not for our size/thickness')
out={}
for pid,(pg,why) in EX.items():
    p=page(pg)
    out[pid]=dict(name=cards[pid],url=p['url'],src='www.halnziye.com',raw=p['raw'],model_on_page=p['model'],exact=True,why=why,row='',specs=p['specs'],kit=[p['pack']] if p['pack'] else [],features=p['features'],images=p['images'],ean='',mpn='')
for pid,(pg,why) in NE.items():
    p=page(pg)
    out[pid]=dict(name=cards[pid],url=p['url'],src='www.halnziye.com',raw=p['raw'],model_on_page=p['model'],exact=False,why=why,row='',specs=[],kit=[],features='',images=[],ean='',mpn='')
json.dump(out,open(B+'facts/Halnziye.json','w'),ensure_ascii=False,indent=1)
none=[p for p in cards if p not in out]
ex=sum(1 for v in out.values() if v['exact'])
open(B+'facts/Halnziye_summary.txt','w').write('''Halnziye: cards %d
exact: %d (the site has one product page per package variant: model code such as HY510-OP2G / HY710-TU5g, title with weight, summary lines and a parameter table; our weight/colour/series match the page; where the weight is only in the model code (TU5g) while the title says ml, noted in why)
not exact: %d (no page with our weight, or only a range "10~30g" / "20 ml", or series overview page; reason in each entry)
none: %d: %s
Site: www.halnziye.com (direct, Chinese only, text kept verbatim; the whole site was crawled: sitemap + links, about 1270 pages, 539 product pages indexed by the "型号：" line).
No EAN, no kit list besides the package field (put in kit). W/mK on our names is the same as on the page for all exact matches. Specs rows are as on the page (model, colour, conductivity, package, application, thermal impedance, viscosity, temperature) plus the parameter table.
Thermalright card 7792575 is another brand, not looked up.
'''%(len(cards),ex,len(out)-ex,len(none),'; '.join(cards[p] for p in none)))
print(len(out),ex,len(none))
print(json.dumps(out['7792568'],ensure_ascii=False)[:1500])
