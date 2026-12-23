#!/usr/bin/env python3
"""Parse saved chinadaier.com product pages: specs, features, gallery images."""
import re, html, json, glob, os
import daier_web_index as d

def clean(s):
    s = re.sub(r'\[/?vc_[^\]]*\]|\[/?[a-z_]+(?: [^\]]*)?\]', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s)))
    return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()

def specs(c):
    out, tables = [], []
    for tb in re.findall(r'<table.*?</table>', c, re.S):
        rows = []
        for tr in re.findall(r'<tr.*?</tr>', tb, re.S):
            cells = [clean(x) for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
            if any(cells):
                rows.append(cells)
        tables.append(rows)
        for r in rows:
            n = len(r)
            if n % 2 == 0 and (n == 2 or any(r[i].rstrip().endswith((':', '\uff1a')) for i in range(0, n, 2))):
                out += [[r[i].rstrip(' :\uff1a'), r[i+1]] for i in range(0, n, 2) if r[i] or r[i+1]]
            else:
                out.append([r[0], ' | '.join(r[1:])])
    return out, tables

def features(c):
    t = re.sub(r'<table.*?</table>', ' ', c, flags=re.S)
    t = re.sub(r'<(br|/p|/li|/h\d|/div)[^>]*>', '\n', t)
    lines = [clean(x) for x in t.split('\n')]
    return '\n'.join(x for x in lines if x)[:3000]

def gallery(path):
    h = open(path).read()
    i = h.find('gallery_swiper swiper')
    j = h.find('gallery_thumb_swiper', i)
    seg = h[i:j] if i >= 0 else ''
    imgs = []
    for u in re.findall(r'(?:data-src|src|href)="(https://www\.chinadaier\.com/wp-content/uploads/[^"]+\.(?:jpe?g|png|webp))"', seg):
        u = re.sub(r'-\d+x\d+(?=\.\w+$)', '', u)
        if u not in imgs:
            imgs.append(u)
    return imgs

def pages():
    idx = {}
    for line in open(d.B + '/src/chinadaier.com/pages/_index.tsv'):
        u, f = line.rstrip('\n').split('\t')
        idx[u] = 'src/chinadaier.com/pages/' + f
    out = {}
    for p in d.posts():
        u = p['url']
        slug = u.split('.com/')[1].strip('/')
        sp, tables = specs(p['html'])
        out[slug] = dict(p, slug=slug, specs=sp, tables=tables, features=features(p['html']),
                         raw=idx.get(u, p['raw']), images=gallery(d.B + '/' + idx[u]) if u in idx else [])
    return out
