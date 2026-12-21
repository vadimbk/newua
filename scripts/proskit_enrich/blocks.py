#!/usr/bin/env python3
"""blocks.py: a card description -> flat list of blocks [kind, text], kind = p, h, li, row (table row, cells joined by ' | '), img, a video or other html.
Styles, font and span tags are dropped, bold text that opens a line stays as plain text. Standard library only."""
import html, re
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.o = []; s.b = ''; s.k = 'p'; s.li = 0; s.cells = None; s.bold = 0; s.nb = 0
    def flush(s, k=None):
        t = re.sub(r'\s+', ' ', s.b.replace('\u200b', '').replace('\ufeff', '')).strip()
        if t:
            kind = s.k
            if kind == 'p' and s.nb >= len(t.replace(' ', '')) * .8 and len(t) < 90: kind = 'h'
            s.o.append([kind, t])
        s.b = ''; s.nb = 0
        if k: s.k = k
    def handle_starttag(s, t, a):
        a = dict(a)
        if t in ('strong', 'b'): s.bold += 1
        elif t in ('h1', 'h2', 'h3', 'h4', 'h5'): s.flush('h')
        elif t == 'li': s.flush('li'); s.li += 1
        elif t in ('ul', 'ol'): s.flush()
        elif t in ('p', 'div'):
            if s.cells is None and not s.li: s.flush('p')
        elif t == 'br':
            if s.cells is not None or s.li: s.b += ' '
            else: s.flush('p')
        elif t == 'tr': s.flush(); s.cells = []
        elif t in ('td', 'th') : s.b = ''; s.nb = 0
        elif t == 'img': 
            if a.get('src'): s.img = a['src']; b, n, k = s.b, s.nb, s.k; s.o.append(['img', a['src']])
        elif t in ('iframe', 'video', 'object'): s.o.append(['video', a.get('src', '')])
        elif t == 'sup': s.b += '^'
    def handle_endtag(s, t):
        if t in ('strong', 'b'): s.bold = max(0, s.bold - 1)
        elif t in ('h1', 'h2', 'h3', 'h4', 'h5'): s.flush('p')
        elif t == 'li': s.flush('p'); s.li = max(0, s.li - 1); s.k = 'li' if s.li else 'p'
        elif t in ('ul', 'ol'): s.flush('p')
        elif t in ('p', 'div') and s.cells is None and not s.li: s.flush('p')
        elif t in ('td', 'th') and s.cells is not None: s.cells.append(re.sub(r'\s+', ' ', s.b).strip()); s.b = ''; s.nb = 0
        elif t == 'tr' and s.cells is not None:
            if any(s.cells): s.o.append(['row', ' | '.join(x for x in s.cells if x)])
            s.cells = None; s.b = ''; s.nb = 0
    def handle_data(s, d):
        s.b += d
        if s.bold: s.nb += len(re.sub(r'\s', '', d))
def dec(s):
    s = s or ''
    if '&lt;' in s: s = html.unescape(s)
    return s
def blocks(s):
    p = P(); p.feed(dec(s)); p.close(); p.flush(); o = []
    for k, t in p.o:
        t = t.replace('^2', '\u00b2').replace('^3', '\u00b3').replace('^', ''); t = re.sub(r'\s*[\u2013\u2014]\s+|\s+[\u2013\u2014]\s*', ' - ', t).replace('\u2013', '-').replace('\u2014', '-').replace('\u00ab', '"').replace('\u00bb', '"').replace('\u201c', '"').replace('\u201d', '"').replace('\u2019', "'")
        if t.strip(' -.;:'): o.append([k, t.strip()])
    return o
