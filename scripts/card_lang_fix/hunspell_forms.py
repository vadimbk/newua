"""Expand the LibreOffice hunspell dictionaries uk.dic+uk.aff and ru.dic+ru.aff into word-form sets (pickle). Usage: hunspell_forms.py <out.pkl> <folder with the 4 files>"""
import re,sys,collections,pickle
def expand(b):
    aff=collections.defaultdict(list); cross={}; flagtype='char'; lines=open(b+'.aff',encoding='utf8').read().split('\n')
    for l in lines:
        if l.startswith('FLAG '): flagtype=l.split()[1]
    for l in lines:
        p=l.split()
        if len(p)>=4 and p[0] in('SFX','PFX'):
            if p[2] in 'YN' and p[3].isdigit(): cross[(p[0],p[1])]=p[2]; continue
            if len(p)<5: p.append('.')
            s=p[2] if p[2]!='0' else ''; a=p[3].split('/'); add=a[0] if a[0]!='0' else ''; cont=a[1] if len(a)>1 else ''
            c=re.compile(p[4]+'$') if p[0]=='SFX' else re.compile('^'+p[4]); aff[p[1]].append((p[0],s,add,cont,c))
    def flags(f):
        if flagtype=='num': return f.split(',')
        if flagtype=='long': return [f[i:i+2] for i in range(0,len(f),2)]
        return list(f)
    out=set()
    def app(w,fl,kinds,depth):
        for x in flags(fl):
            for k,s,add,cont,c in aff.get(x,()):
                if k not in kinds: continue
                if k=='SFX':
                    if not w.endswith(s) or not c.search(w): continue
                    n=(w[:-len(s)] if s else w)+add
                else:
                    if not w.startswith(s) or not c.search(w): continue
                    n=add+w[len(s):]
                out.add(n.lower())
                if cont and depth<2: app(n,cont,kinds,depth+1)
                if k=='PFX': app(n,fl,('SFX',),depth+1) if depth==0 else None
    for l in open(b+'.dic',encoding='utf8').read().split('\n')[1:]:
        l=l.split('\t')[0].split(' ')[0].strip()
        if not l: continue
        if l.startswith('+cs='): l=l[4:]
        w,_,f=l.partition('/'); out.add(w.lower())
        if f: app(w,f,('SFX','PFX'),0)
    return out
import os; os.chdir(sys.argv[2])
d={b:{w.replace('ё','е') if b=='ru' else w for w in expand(b)} for b in('uk','ru')}
pickle.dump(d,open(sys.argv[1],'wb')); print({k:len(v) for k,v in d.items()})
