#!/usr/bin/env python3
"""old_text.py <work dir>: the present texts of the cards (before_ls_dump.json) split into blocks -> old.json
pid -> {lang: {intro: [paragraphs], specs: [[name, value]], feats: [..], kit: [..], other: [[heading, [items]]], nums: [numbers of the whole text]}}.
A block starts at a heading (h2-h4, a strong/b line of its own); its items are <li> or lines. "Name: value" items of a spec block are specs."""
import html, json, re, sys
W = sys.argv[1]; D = json.load(open(W + '/before_ls_dump.json'))
SPEC = re.compile(r'(технические|технічні|характеристик)', re.I); FEAT = re.compile(r'особенност|особливост|преимуществ|переваг', re.I); KIT = re.compile(r'комплект', re.I)
def clean(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).replace('\u00a0', ' ').strip(' ;')
def split(t):
    t = html.unescape(html.unescape(t or ''))
    t = re.sub(r'<(strong|b)>\s*([^<]{2,60}?)\s*:?\s*</\1>\s*(?=<(?:br|/p|ul|p)\b)', r'<h3>\2</h3>', t)
    parts = re.split(r'(<h[2-4][^>]*>.*?</h[2-4]>)', t, flags=re.S)
    o = {'intro': [], 'specs': [], 'feats': [], 'kit': [], 'other': [], 'nums': re.findall(r'\d+(?:[.,]\d+)?', clean(t))}
    head = None
    for p in parts:
        if re.match(r'<h[2-4]', p): head = clean(p).rstrip(':'); continue
        items = [clean(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', p, re.S)]
        if not items: items = [clean(x) for x in re.split(r'<br\s*/?>|</p>|\n', p) if clean(x)]
        items = [x for x in items if x]
        if head is None:
            o['intro'] += items; continue
        if SPEC.search(head):
            for x in items:
                m = re.match(r'(.{2,80}?)\s*[:\-]\s+(.+)$', x)
                o['specs'].append([m.group(1).strip(), m.group(2).strip()] if m else ['', x])
        elif FEAT.search(head): o['feats'] += items
        elif KIT.search(head): o['kit'] += items
        else: o['other'].append([head, items])
    return o
out = {pid: {lang: split(p['desc'].get(lang, '')) for lang in ('2', '3')} for pid, p in D.items()}
json.dump(out, open(W + '/old.json', 'w'), ensure_ascii=False, indent=0)
import collections
c = collections.Counter()
for v in out.values():
    for lang in ('2', '3'):
        for k in ('intro', 'specs', 'feats', 'kit', 'other'): c[lang + k] += bool(v[lang][k])
print(dict(c))
