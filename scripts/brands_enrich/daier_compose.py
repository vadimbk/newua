import re, json, sys, os, subprocess
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from daier_models import cards
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
S=B+'src/'
ev=[p for p in json.load(open(S+'evelta/parsed.json')) if 'searchuuid' not in p['url']]
rc=json.load(open(S+'rcs/parsed.json'))
COL={'red':['красн','червон','red'],'black':['чёрн','черн','чорн','black'],'white':['бел','біл','white'],
 'yellow':['жёлт','желт','жовт','yellow'],'green':['зелён','зелен','зелен','green'],'blue':['син','blue'],
 'orange':['оранж','orange'],'chrome':['хром','chrome'],'transparent':['прозор','прозрач','transparent','clear']}
def card_cols(name):
    n=name.lower(); s=set()
    for c,ws in COL.items():
        if any(w in n for w in ws if not w.isascii()): s.add(c)
    return s
def text_cols(t):
    t=t.lower(); s=set()
    for c,ws in COL.items():
        for w in ws:
            if re.search(r'(?<![a-zа-яіїє])'+w,t): s.add(c); break
    return s
SUF={'R':'red','G':'green','Y':'yellow','B':'blue','W':'white','BK':'black','BL':'blue','O':'orange','GN':'green','RD':'red','BU':'blue'}
def nrm(s): return re.sub(r'[^A-Z0-9]','',s.upper())
def pins(t):
    m=re.findall(r'(\d+)\s*-?\s*(?:pin|контакт)',t,re.I); return set(m)
def strict(m,t):
    r=re.compile(r'(?<![A-Z0-9])'+re.escape(m.upper()).replace(r'\-',r'[-\s]?')+r'(?![A-Z0-9]|-[A-Z0-9]|\.\d)')
    return bool(r.search(t.upper()))
def nrm(s): return re.sub(r'[^A-Z0-9]','',s.upper())
def pins(t):
    m=re.findall(r'(\d+)\s*-?\s*(?:pin|контакт)',t,re.I); return set(m)
def is_daier(p,src):
    t=(p['title']+' '+p.get('brand','')+' '+p['url']).lower()
    if src=='ev': return p['brand']=='Daier'
    return 'daier' in t or p['brand']=='Daier'
TOK=re.compile(r'[A-Za-z0-9][A-Za-z0-9\-\./()]*')
def tokens(t):
    out=[]
    for x in TOK.findall(t):
        x=x.strip('();,.:')
        if not x: continue
        out.append(x)
        for y in re.split(r'[/()]',x):
            if y and y!=x: out.append(y)
    return out
def code_rel(m,texts):
    """texts: list of strings; returns ('same'|'sibling'|None, token)"""
    nm=nrm(m); sib=None
    for t in texts:
        for tok in tokens(t):
            n=nrm(tok)
            if n==nm: return 'same',tok
            if n.startswith(nm) and len(n)>len(nm) and not sib: sib=tok
    return ('sibling',sib) if sib else (None,'')
BTN=re.compile(r'([A-Za-z]+)\s+Button',re.I)
def title_cols(p,src):
    t=p['title']
    if src=='ev':
        s=set()
        for w in BTN.findall(t): s|=text_cols(w)
        if not s and not re.search(r'housing',t,re.I): s=text_cols(t)
        if not s and 'Color' in ' '.join(k for k,v in p['specs']): s=text_cols(' '.join(v for k,v in p['specs'] if k.startswith('Color')))
        return s
    s=text_cols(t)
    if not s: s=text_cols(' '.join(v for k,v in p['specs'] if k in('Підсвічування','Колір')))
    return s
def page_text(p,src):
    return p['title']+' '+' '.join(k+' '+v for k,v in p['specs'])+' '+(p['desc'] if src=='ev' else '')
def amps(t):
    t=t.replace('\u0410','A').replace(',','.')
    return set(re.findall(r'(\d+(?:[.,]\d+)?)\s*A\b',t))
def evalc(card,p,src):
    pid,upc,q,name,m=card
    mis=[]; info=[]
    if src=='ev':
        title_code=re.search(r' - ([A-Za-z0-9][A-Za-z0-9\-\./]*)$',p['title'])
        tc=title_code.group(1) if title_code else ''
        codes=[x for x in [p['mpn'], p['sku'][4:] if p['sku'].startswith('408-') else p['sku']] if x]
        rel,tok=code_rel(m,[tc] if tc else [])
        if not rel: rel,tok=code_rel(m,codes+[p['title']])
        if rel=='same' and codes and nrm(codes[0])!=nrm(tok) and tc and nrm(tc)==nrm(tok):
            info.append('page title says %s but the MPN field says %s'%(tok,codes[0]))
        if rel=='same' and not tc and codes and nrm(codes[0])!=nrm(m):
            rel='sibling'; tok=codes[0]
        if rel=='same' and tc and codes and nrm(codes[0])==nrm(m) and nrm(tc)!=nrm(m):
            rel='sibling'; tok=tc; info.append('MPN field says %s but the page title says %s'%(codes[0],tc))
        mp=p['mpn']
    else:
        rel,tok=code_rel(m,[p['title']])
        mp=''
    if not rel: return None
    colsuf=None
    if rel=='sibling':
        rest=nrm(tok)[len(nrm(m)):]
        if rest in('R','G','Y','B','O') and src=='ev':
            colsuf=SUF[rest]
        else:
            mis.append('page code %s differs from model %s (extra %s): other variant, not proven the same product'%(tok,m,rest))
    cc=card_cols(name); pcs=title_cols(p,src)
    if colsuf:
        if pcs and colsuf not in pcs: mis.append('page code %s says %s but title shows %s'%(tok,colsuf,'/'.join(sorted(pcs))))
        pcs={colsuf}
        if not cc: mis.append('page code is %s (%s variant) while the card has no colour'%(tok,colsuf))
        else: info.append('page code %s is the %s variant of the model'%(tok,colsuf))
    if cc:
        if pcs and not (cc&pcs): mis.append('colour of card is %s but the page shows %s'%('/'.join(sorted(cc)),'/'.join(sorted(pcs))))
        elif not pcs:
            full=text_cols(page_text(p,src))
            if cc&full: info.append('colour %s is stated only in the page text, not in the title'%'/'.join(sorted(cc&full)))
            else: mis.append('page does not state the colour of the card (%s)'%'/'.join(sorted(cc)))
    dai=is_daier(p,src)
    if not dai: mis.append('page does not name Daier as maker (maker field: %s)'%(p['brand'] or 'none'))
    cp=pins(name); pp=pins(p['title'])
    if src=='ev': pp|=set(re.findall(r'^\d+$',next((v for k,v in p['specs'] if k.lower().startswith('number of pins')),'')))
    else: pp|=pins(' '.join(v for k,v in p['specs']))
    if cp and pp and not (cp&pp): mis.append('pins differ: card %s, page %s'%('/'.join(sorted(cp)),'/'.join(sorted(pp))))
    ca=amps(name); pa=amps(' '.join(v for k,v in p['specs'] if 'ating' in k or 'агрузоч' in k or 'вантаж' in k)+' '+p['title'])
    if ca and pa and not (ca&pa): info.append('rating differs: card %s A, page %s A'%('/'.join(sorted(ca)),'/'.join(sorted(pa))))
    ex=not mis
    notes=[]
    if ex: notes.append('code %s on the page matches model %s (%s)'%(tok,m,'MPN field' if mp else 'title'))
    if ex and cc and pcs: notes.append('colour %s matches'%'/'.join(sorted(cc&pcs)))
    notes+=mis+info
    return dict(p=p,src=src,rel=rel,ex=ex,notes=notes,score=(10 if ex else 0)+(3 if rel=='same' else 0)+(1 if dai else 0)-len(mis))
def build(card,c):
    pid,upc,q,name,m=card; p=c['p']; src=c['src']
    if src=='ev':
        specs=[[k.rstrip(':'),v] for k,v in p['specs'] if not (k in('Quantity',) or k.startswith('Buy '))]
        images=p['images']; mpn=p['mpn']; raw=p['file'].replace(B,'')
    else:
        specs=[[k,v] for k,v in p['specs']]
        im=p['images']; stem=re.sub(r'-\d+\.\w+$','',im[0]) if im else ''
        images=[u for u in im if stem and u.startswith(stem)]; mpn=''; raw=p['file'].replace(B,'')
    return {'name':name,'url':p['url'],'src':'evelta.com' if src=='ev' else 'rcscomponents.kiev.ua','raw':raw,
      'model_on_page':mpn or p['title'],'exact':c['ex'],'why':'; '.join(c['notes']),'row':'','specs':specs,'kit':[],
      'features':feat_text(p,src),'images':images,'ean':'','mpn':mpn}
def feat_text(p,src):
    if src=='ev': return re.sub(r'^[^A-Za-z]*h2>\s*','',p['desc'])[:3000]
    return next((v for k,v in p['specs'] if k=='Опис'),'')
def main():
    facts={}; 
    for card in cards():
        pid,upc,q,name,m=card
        if not m: continue
        cs=[]
        for p in ev:
            c=evalc(card,p,'ev')
            if c: cs.append(c)
        for p in rc:
            c=evalc(card,p,'rc')
            if c: cs.append(c)
        if not cs: continue
        cs.sort(key=lambda c:(-c['score'],0 if c['src']=='ev' else 1))
        best=cs[0]; f=build(card,best)
        alt=[]
        for c in cs[1:8]:
            alt.append({'url':c['p']['url'],'exact':c['ex'],'why':'; '.join(c['notes'])})
        f['alt']=alt
        facts[pid]=f
    return facts
if __name__=='__main__':
    f=main(); json.dump(f,open('/tmp/claude-33/s/325420260243/scratchpad/daier_v1.json','w'),ensure_ascii=False,indent=0)
    L=[]
    for card in cards():
        pid=card[0]; x=f.get(pid)
        L.append('%s %s | %s'%(pid,card[4],card[3][:50])+('\n   -> %s %s | %s'%('EXACT' if x['exact'] else 'no',x['url'][-60:],x['why'][:200]) if x else '\n   -- none'))
    open('/tmp/claude-33/s/325420260243/scratchpad/v1.txt','w').write('\n'.join(L))
    print(len(f),sum(1 for x in f.values() if x['exact']))
