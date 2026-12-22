#!/usr/bin/env python3
"""rozetka.py <work dir>: Rozetka API data for the cards without a maker page -> rozetka/<pid>.json (list of {id, title, article, seller, specs, images}) and rozetka.json.
A product counts only when our article stands in its title or article field. Eight threads, a pause between requests, stops after 10 refusals. Restartable."""
import json, os, re, sys, threading, time, collections
from curl_cffi import requests
W = sys.argv[1]; D = json.load(open(W + '/before_ls_dump.json')); H = json.load(open(W + '/hit_all.json')); O = W + '/rozetka'; os.makedirs(O, exist_ok=True)
nz = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower()); st = collections.Counter(); B = 'https://product-api.rozetka.com.ua/v4/goods/%s?front-type=xl&country=UA&lang=ua&goodsId=%s'
T = [(p, (c['mpn'] or c['upc'].split('-', 1)[1]).strip()) for p, c in D.items() if p not in H]
def run(k):
    s = requests.Session(impersonate='chrome')
    def get(u, **kw):
        r = s.get(u, timeout=20, **kw); time.sleep(.15)
        if r.status_code != 200: raise RuntimeError(r.status_code)
        return r.json().get('data') or {}
    for p, a in T[k::8]:
        f = '%s/%s.json' % (O, p)
        if os.path.exists(f): continue
        if st['refused'] > 10: return
        try:
            key = nz(re.sub(r'-(XJ|QZ|QW)$', '', a)); out = []
            for g in (get('https://search.rozetka.com.ua/ua/search/api/v6/', params={'text': 'stanley ' + a}).get('goods') or [])[:4]:
                m = get(B % ('get-main', g['id']))
                if not m or (key not in nz(m.get('title')) and key != nz(m.get('article'))): continue
                ch = get(B % ('get-characteristic', g['id'])) or []
                out.append({'id': g['id'], 'title': m.get('title'), 'article': m.get('article'), 'seller': m.get('seller_id'), 'images': [i['original']['url'] for i in m.get('images') or [] if i.get('original')],
                            'specs': [[o['title'], '; '.join(str(v['title']) for v in o['values'] if v.get('title'))] for q in ch for o in q.get('options', [])]})
                if len(out) == 2: break
            json.dump(out, open(f, 'w'), ensure_ascii=False); st['hit' if out else 'none'] += 1
        except Exception as e: st['err'] += 1; st['refused'] += str(e) in ('403', '429'); time.sleep(3)
th = [threading.Thread(target=run, args=(k,)) for k in range(8)]
for t in th: t.start()
while any(t.is_alive() for t in th): time.sleep(15); print(dict(st), 'of', len(T), flush=True)
R = {f[:-5]: json.load(open(O + '/' + f)) for f in os.listdir(O)}; R = {k: v for k, v in R.items() if v}; json.dump(R, open(W + '/rozetka.json', 'w'), ensure_ascii=False); print('DONE', len(R), dict(st))
