#!/usr/bin/env python3
"""parse.py <work dir>: toya/*.html -> toya.json: code -> {url, title, crumbs, rows: [[name, value]], text: [lines], img: [urls]} and params.txt
(every name of the maker's table with the number of cards and samples). Page text is data only. Runs in 8 processes."""
import collections, html, json, os, re, sys
from multiprocessing import Pool
W = sys.argv[1]
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
def one(f):
    h = open('%s/toya/%s' % (W, f), encoding='utf-8').read(); u = re.search(r'<!-- URL (\S+)', h).group(1)
    h = re.sub(r'(?s)<(script|style|svg)\b.*?</\1>', '', h); rows = []
    sec = lambda i: (re.search(r'(?s)<section[^>]*id="%s".*?</section>' % i, h) or [''])[0]
    for m in re.finditer(r'(?s)dictionary__name_txt">(.*?)</span>(.*?)(?=dictionary__name_txt|</section>|$)', h):
        v = ', '.join(x for x in (txt(v) for v in re.findall(r'(?s)dictionary__value_txt">(.*?)</span>', m.group(2))) if x)
        if v and [txt(m.group(1)), v] not in rows: rows.append([txt(m.group(1)), v])
    d = re.sub(r'(?i)<(?:li|p|div|h\d|tr|br|td)\b[^>]*>', '\n', sec('projector_longdescription')); lines = []
    for x in d.split('\n'):
        x = txt(x)
        if x and x not in lines: lines.append(x)
    img = {}
    for x in re.findall(r'["\'\s](?:https://toya24\.pl)?(/hpeciai/[0-9a-f]+/pol_(?:p[a-z]|il)_[^"\'\s,]+)', sec('projector_photos') or h):
        m = re.search(r'/pol_(\w+?)_.*-(\d+)_(\d+)\.(\w+)$', x)
        if m and m.group(2) in u: img.setdefault(int(m.group(3)), {})[m.group(1)] = x
    t = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', h)
    bc = re.search(r'(?s)<div[^>]*id="breadcrumbs".*?</ol>|<div[^>]*id="breadcrumbs".*?</ul>', h)
    return f[:-5], dict(url=u, title=txt(t.group(1)) if t else '', crumbs=[txt(x) for x in re.findall(r'(?s)<li[^>]*>(.*?)</li>', bc.group(0))] if bc else [], rows=rows, text=lines, img=[img[k] for k in sorted(img)])
if __name__ == '__main__':
    fs = sorted(f for f in os.listdir(W + '/toya') if f.endswith('.html'))
    with Pool(8) as p: O = dict(p.imap_unordered(one, fs, 40))
    json.dump(O, open(W + '/toya.json', 'w'), ensure_ascii=False); C = collections.Counter(); V = collections.defaultdict(collections.Counter)
    for o in O.values():
        for k, v in o['rows']: C[k] += 1; V[k][v] += 1
    open(W + '/params.txt', 'w').write('\n'.join('%d\t%s\t%d vals: %s' % (n, k, len(V[k]), ' ;; '.join(v[:60] for v, _ in V[k].most_common(6))) for k, n in C.most_common()))
    q = lambda f: sum(bool(f(o)) for o in O.values())
    print(len(O), 'pages; no rows', q(lambda o: len(o['rows']) < 4), 'no text', q(lambda o: not o['text']), 'no img', q(lambda o: not o['img']), 'params', len(C), 'photos', sum(len(o['img']) for o in O.values()), 'sizes', collections.Counter(k for o in O.values() for i in o['img'] for k in i))
