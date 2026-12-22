import re,glob,os,html,json
from txtlib import txt
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
PD=B+'src/en.owon.com.cn/productsdetail/'
def pagefile(slug):
    f=PD+slug+'.html'
    if os.path.exists(f): return f
    c=glob.glob(PD+'**/'+slug.split('/')[-1]+'.html',recursive=True)
    return c[0] if c else None
def tables(s):
    out=[]
    for tb in re.findall(r'<table.*?</table>',s,flags=re.S):
        rows=[]
        for r in re.findall(r'<tr.*?</tr>',tb,flags=re.S):
            cells=[re.sub(r'\s*\n\s*',' ',txt(c)).strip() for c in re.findall(r'<t[dh].*?</t[dh]>',r,flags=re.S)]
            rows.append(cells)
        out.append(rows)
    return out
