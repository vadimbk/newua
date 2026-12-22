import json,re,subprocess,glob,os
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
S={s['id']:s for s in json.load(open(B+'src/woer/series_parsed.json'))}
cards=json.load(open(B+'emt_brand_cards.json'))['Woer']
def fl(x): return float(x.replace(',','.').replace('\u200b','').strip())
def size(name):
    m=re.search(r'(\d+(?:[.,]\d+)?)\s*/\s*(\d+(?:[.,]\d+)?)\s*мм',name)
    return (fl(m.group(1)),fl(m.group(2))) if m else None
def pdftext(s):
    out=[]
    for p in s['pdf']:
        fn=os.path.basename(p.split('fileName=')[1])
        for f in glob.glob(B+'src/woer/pdf/'+s['id']+'__'+fn.replace('.pdf','')+'.txt'):
            out.append((p,f))
    return out
def base(sid,row_specs,why,exact,row,alt):
    s=S[sid]; pdf=pdftext(s)
    d={'url':s['url'],'src':'en.woer.com','raw':s['file'].replace(B,''),'model_on_page':s['head'].split(' ')[0] if not sid.endswith('_4') else 'SBRS-(3X)G',
       'exact':exact,'why':why,'row':row,'specs':row_specs+[[r[0],r[1]+' ('+r[2]+')'] for r in s['tables'][0][1:] if len(r)==3],
       'kit':[],'features':re.sub(r'\s+',' ',s['features'])[:3000],'images':['https://en.woer.com'+i for i in s['images'][:3]],'ean':'','mpn':'','alt':alt}
    if pdf:
        d['datasheet']={'url':'https://en.woer.com'+pdf[0][0],'raw':pdf[0][1].replace(B,'')[:-4]+'.pdf','text':re.sub(r'[ \t]+',' ',open(pdf[0][1],errors='replace').read()).strip()[:6000]}
    return d
def sbrs_row(sid,a,b):
    t=S[sid]['tables'][2]
    for r in t[2:]:
        if abs(fl(r[1])-a)<0.06 and abs(fl(r[3])-b)<0.06: return r
def sbrs_specs(r):
    return [['Size, inch',r[0]],['Size, mm (expanded)',r[1]],['After recovery: Inner Diameter Min (mm)',r[2]],['After recovery: Inner Diameter Max (mm)',r[3]],['Total Wall Thickness (mm)',r[4]],['Adhesive Thickness (mm)',r[5]],['Spool Length M/spool',r[6]]]
def rsfr_row(sid,a):
    t=S[sid]['tables'][1]
    for r in t[2:]:
        try:
            if abs(fl(r[1])-a)<0.01: return r
        except: pass
def rsfr_specs(r):
    return [['Size, inch',r[0].replace('\u200b','')],['Size, mm (as supplied)',r[1]],['As supplied: Inner Diameter (mm)',r[2]],['After recovery: Inner Diameter Max (mm)',r[3]],['Wall Thickness Nom (mm)',r[4]],['Spool Length M/spool',r[5].replace('\u200b','')]]
facts={}; none=[]
for pid,upc,q,name in cards:
    pid=str(pid); sz=size(name); f=None
    if re.search(r'W-1SB\(3X\)|с клеем',name) and sz and 'оплёт' not in name:
        r=sbrs_row('product_1002_4',*sz)
        if r:
            alt=[{'url':S['product_1002_493']['url'],'exact':False,'why':'halogen-free SBRS-(3X)H, same size row (wall %s)'%(sbrs_row('product_1002_493',*sz) or ['']*5)[4]}]
            nm='W-1SB(3X)' if 'W-1SB' in name else 'unnamed Woer adhesive-lined tube'
            f=base('product_1002_4',sbrs_specs(r),
              'size row %s/%s mm found in the SBRS-(3X)G table (expanded %s, recovered ID max %s) - row proven; series NOT proven: card says %s, the name is not on en.woer.com. A supplier listing (sourcing.hktdc.com, Model W-1-SB 2X 3X 4X, brand WOER, same adhesive-lined dual wall description, 2:1/3:1/4:1) says W-1-SB is the Woer adhesive-lined dual wall family, 3X = 3:1, but it does not say whether G or halogen-free H'%(sz[0],sz[1],r[1],r[3],nm),
              False,'%s inch / %s mm'%(r[0],r[1]),alt)
    elif re.search(r'W-1-H|RSFR-105|RSFR-135G|Термотрубка Woer 25',name) and sz and 'оплёт' not in name:
        r=rsfr_row('product_1004_55',sz[0])
        if r:
            rec=fl(r[3]); match=abs(rec-sz[1])<0.06
            if 'W-1-H' in name: nm='W-1-H'
            elif 'RSFR-105' in name: nm='RSFR-105'
            elif 'RSFR-135G' in name: nm='RSFR-135G(2X)'
            else: nm='unnamed Woer tube'
            why='card %s %s/%s mm: RSFR-H table row size %s mm has as-supplied ID %s and recovered ID %s - %s; series NOT proven: the name %s is not on en.woer.com or in any Woer PDF I could read; RSFR-H (2:1 single wall, -55..125C, VW-1) is only the nearest candidate'%(nm,sz[0],sz[1],r[1],r[2],r[3],'recovered size equals the card' if match else 'recovered size DIFFERS from the card (%s vs %s)'%(r[3],sz[1]),nm)
            if nm=='RSFR-105': why+='; RSFR-105H is listed as a Woer part by LCSC/xonelec/platan (RSFR-H.pdf), but their datasheets could not be read here'
            if nm=='RSFR-135G(2X)': why+='; RSFR-135G(2X) is listed as a Woer part by a Singapore reseller (eezee.sg) and in the Woer catalogue, datasheet not readable here; may belong to a different (G) series than RSFR-H'
            f=base('product_1004_55',rsfr_specs(r),why,False,'%s mm (recovered %s)'%(r[1],r[3]),[{'url':S['product_1004_50']['url'],'exact':False,'why':'RSFR-H(H) halogen-free thin wall, same nominal sizes'}])
    elif 'силиконовая' in name:
        m=re.search(r'(\d+)мм',name)
        if m:
            t=S['product_1114_523']['tables'][0]
            for r in t[2:]:
                if abs(fl(r[0])-float(m.group(1)))<0.01:
                    f=base('product_1114_523',[['Size (mm)',r[0]],['Tolerance (mm)',r[1]],['Average wall thickness Min (mm) 1200V/1500V/2500V/4000V/7000V',' / '.join(r[2:7])],['Packing standard M/Spool',r[7]]],
                      'only a size and voltage coincidence: SRG-N/W is a fibreglass-braided silicone rubber sleeve with a %s mm row and a 2500V column; the card is not stated to be Woer or SRG-N/W'%r[0],False,r[0]+' mm',[]); break
    if f:
        f['name']=name; facts[pid]=f
    else: none.append((pid,name))
json.dump(facts,open(B+'facts/Woer.json','w'),ensure_ascii=False,indent=1)
print(len(cards),len(facts),len(none))
for p,n in none: print(p,n[:70])
