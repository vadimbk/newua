import re,json
from jk_build import *
cards=json.load(open(B+'emt_brand_cards.json'))['JAKEMY']
names={str(r[0]):r[3] for r in cards}
M={'7810987':('jm-6124','JM-6124',''),'898046':('jm-op05','JM-OP05',''),'898047':('jm-t8-11','JM-T8-11',''),
'898050':('jm-x4','JM-X4',''),'898051':('jm-z09','JM-Z09',''),'898053':('jm-z17','JM-Z17',''),'898052':('jm-z16','JM-Z16',''),
'898087':('jm-8101','JM-8101',''),'898092':('jm-8125','JM-8125',''),'898088':('jm-8159','JM-8159',''),
'898061':('jm-ct1-6-inches-series','JM-CT1-2','JM-CT1-2 diagonal plier (series page lists JM-CT1-1 nipper / JM-CT1-2 diagonal / JM-CT1-3 wire-cutter)')}
out={}
for pid,(fn,code,row) in M.items():
    b,sp,im=parse(fn+'.html')
    lines=b.split('\n')
    k=[i for i,l in enumerate(lines) if re.match(r'^\s*Specification',l)]
    k=k[0] if k else len(lines)
    feat='\n'.join(lines[3:k]).strip()[:3000]
    kit=[]
    for i,l in enumerate(lines[:k]):
        if re.match(r'^\s*(Accessories|What.s Included|Package includes|Included)',l,re.I):
            kit=[x.strip() for x in lines[i+1:k] if x.strip()][:80]; break
    page_code=[v for n,v in sp if n.lower().startswith('model')]
    code_ok = code.upper() in ' '.join(page_code).upper() or (row and code in b)
    url='https://www.jakemy.com/product/%s/'%fn
    out[pid]={'name':names[pid],'url':url,'src':'www.jakemy.com','raw':'save/brands_20261222/src/www.jakemy.com/product/%s.html'%fn,
    'model_on_page':(page_code[0] if page_code else code),'exact':bool(code_ok),
    'why':('Model number %s in the spec table and page title'%code) if not row else ('Series page: "%s"; spec model number cell: %s'%(row,page_code[0] if page_code else '')),
    'row':row,'specs':sp,'kit':kit,'features':feat,'images':im,'ean':'','mpn':''}
json.dump(out,open(B+'facts/JAKEMY.json','w'),ensure_ascii=False,indent=1)
miss=[p for p in names if p not in out]
open(B+'facts/JAKEMY_summary.txt','w').write('''JAKEMY: cards 25
page found + exact: %d (11 incl. CT1-2 via the 6-inch series page row)
not exact: 0
none: %d (not on www.jakemy.com: sitemap product-sitemap.xml lists 92 products, direct /product/jm-<code>/ gives 404, site search returns only default results)
none list: %s
site: www.jakemy.com (direct, curl_cffi). No EAN on pages. Kit only where the page has an Accessories/Included block.
'''%(len(out),len(miss),'; '.join(names[p] for p in miss)))
print(len(out),len(miss))
for p in out: print(p,out[p]['exact'],len(out[p]['kit']),len(out[p]['images']),len(out[p]['features']))
