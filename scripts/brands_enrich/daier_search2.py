import re, json, sys, urllib.parse, html
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
import daier_search as S
from daier_search import get, B, safe
from concurrent.futures import ThreadPoolExecutor
none=set(open('/tmp/claude-33/s/325420260243/scratchpad/none_models.txt').read().split())
vars_=set()
for m in none:
    vars_.add(m.replace('-',''))
    if '/' in m: vars_.add(m.split('/')[0])
    parts=m.split('-')
    if len(parts)>2: vars_.add('-'.join(parts[:2]))
vars_-=set(S.models)
def ev(m):
    h=get('https://evelta.com/search.php?search_query='+urllib.parse.quote(m), B+'evelta/s_'+safe(m)+'.html').decode('utf8','replace')
    return m,[(u,html.unescape(t).strip()) for u,t in re.findall(r'<h4 class="card-title">\s*<a href="([^"]+)"[^>]*>([^<]*)</a>',h)]
def rc(m):
    h=get('https://www.rcscomponents.kiev.ua/search?q='+urllib.parse.quote(m), B+'rcs/s_'+safe(m)+'.html').decode('utf8','replace')
    seen={}
    for u,t in re.findall(r'<a[^>]+href="(/product/[^"]+)"[^>]*>([^<]{3,200})</a>',h): seen.setdefault(u,html.unescape(t).strip())
    return m,list(seen.items())
with ThreadPoolExecutor(5) as ex:
    E=dict(ex.map(ev,sorted(vars_))); R=dict(ex.map(rc,sorted(vars_)))
json.dump({'ev':E,'rcs':R},open(B+'search2_results.json','w'),indent=0)
def norm(s): return re.sub(r'[^A-Z0-9]','',s.upper())
for m in sorted(vars_):
    hits=[t for u,t in E[m] if norm(m) in norm(t)]+[t for u,t in R[m] if norm(m) in norm(t) or norm(m) in norm(u)]
    if hits: print(m,hits[:3])
print(len(vars_))
