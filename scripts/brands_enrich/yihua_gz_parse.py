#!/usr/bin/env python3
"""Parse saved factory-site and Alibaba pages into src/yihua-gz/parsed.json. Run with python3 -I."""
import re, json, glob, os, html
from html.parser import HTMLParser
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'

class Desc(HTMLParser):
    """Text and images inside every div.description_box; table rows become 'a | b'."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0; self.out = []; self.imgs = []; self.skip = 0; self.cell = 0
    def handle_starttag(self, t, a):
        a = dict(a)
        if t in ('style', 'script'): self.skip += 1
        if t == 'div':
            if self.depth: self.depth += 1
            elif 'description_box' in (a.get('class') or ''): self.depth = 1
        if not self.depth: return
        if t == 'img':
            u = a.get('data-src') or a.get('src')
            if u and u not in self.imgs: self.imgs.append(u)
        if t in ('td', 'th'): self.out.append(' | '); self.cell = 1
        elif t == 'tr': self.out.append('\n'); self.cell = 0
        elif t in ('p', 'br', 'li', 'div', 'h1', 'h2', 'h3', 'h4'): self.out.append(' ' if self.cell else '\n')
    def handle_endtag(self, t):
        if t in ('style', 'script'): self.skip = max(0, self.skip - 1)
        if not self.depth: return
        if t == 'div': self.depth -= 1
        if t in ('td', 'th'): self.cell = 0
        elif t in ('tr', 'table'): self.out.append('\n'); self.cell = 0
        elif t in ('p', 'li', 'h1', 'h2', 'h3', 'h4'): self.out.append(' ' if self.cell else '\n')
    def handle_data(self, d):
        if self.depth and not self.skip: self.out.append(d.replace('\n', ' '))
    def text(self):
        s = ''.join(self.out).replace('\xa0', ' ')
        lines = [re.sub(r'\s+', ' ', l).strip(' |').strip() for l in s.split('\n')]
        return '\n'.join(l for l in lines if l)

urls = {}
for l in open(B + 'yihua-gz/pages/urls.tsv'):
    f, u = l.rstrip('\n').split('\t'); urls[f] = u
res = {}
for f in sorted(glob.glob(B + 'yihua-gz/pages/products_*.html')):
    h = open(f, errors='ignore').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    d = Desc(); d.feed(h)
    imgs = []
    for u in re.findall(r'data-large="([^"]+)"', h):
        if u not in imgs: imgs.append(u)
    res[os.path.basename(f)] = {'url': urls[os.path.basename(f)], 'raw': 'save/brands_20261222/src/yihua-gz/pages/' + os.path.basename(f),
        'title': html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else '', 'text': d.text(), 'images': imgs, 'desc_images': d.imgs}
json.dump(res, open(B + 'yihua-gz/parsed.json', 'w'), indent=1, ensure_ascii=False)
print(len(res))
