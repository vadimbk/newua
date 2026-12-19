import re,html,sys
sys.path.insert(0,'.')
from clean128 import clean
def load(p):
    s=clean(open(p,encoding='utf-8').read())
    s=s.replace(' aria-level="1"','')
    s=re.sub(r'&ndash;|&mdash;',' - ',s)
    s=s.replace('&#39;',"'").replace('&quot;','"')
    s=re.sub(r'<(\w+)>\s*</\1>','',s)          # empty tags
    s=re.sub(r' {2,}',' ',s)
    s=re.sub(r'(\w)<a href',r'\1 <a href',s)
    s=re.sub(r'(<a href="[^"]*">) ',r' \1',s)   # space inside anchor start -> outside
    s=re.sub(r' {2,}',' ',s)
    s=re.sub(r'(\n\s*)+\n','\n\n',s)
    return s.strip()
def blocks(s):
    return [b.strip() for b in re.split(r'\n\s*\n',s) if b.strip()]
for n,lang,hl in ((2,'ru','osveshhenie-garazha-prodolzhenie'),(3,'uk','blogarticle_id=127')):
    a=blocks(load(f'a128/prod/cur_{n}.html')); d=blocks(load(f'a127/prod/cur_{n}.html'))
    a=[b for b in a if not ('blogarticle_id=127' in b or 'prodolzhenie' in b or 'prodovzhennya' in b)]
    d=[b for b in d if 'blogarticle_id=128' not in b and b!='<div class="art-products"></div>']
    # split glued blocks (div + h2 on one line)
    first=True
    d=[b.replace('<div class="art-products"></div>\n','') for b in d]
    out='\n\n'.join(a+d)+'\n'
    if n==3 and '<!--more-->' not in out:
        out=out.replace('</p>','<!--more--></p>',1)
    open(f'a128/new_{n}.html','w',encoding='utf-8').write(out)
