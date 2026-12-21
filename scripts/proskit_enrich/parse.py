#!/usr/bin/env python3
"""parse.py <work dir>: pages/<slug>.<lang>.html -> models.json: slug -> {en|zh: title, intro, feats, tables, photos, detail, files}
photos = gallery of the maker, detail = pictures of the text block (Chinese posters, used only by eye). Standard library only."""
import glob, html, json, os, re, sys, collections
W = sys.argv[1]
LIG = {'\u2103': '\u00b0C', '\u02da': '\u00b0', '\uff5e': '~', '\uff0d': '-', '\uff1c': '<', '\uff1e': '>', '\uff0b': '+', '\uff05': '%', '\uff0c': ', ', '\uff1b': '; ', '\uff1a': ': ', '\uff08': '(', '\uff09': ')', '\u2126': '\u03a9', '\u00b5': '\u03bc',
       '\uff02': '"', '\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"', '\u00d7': 'x', '\u2573': 'x', '\uff0a': '*', '\xa0': ' ', '\u25cf': '', '\u2022': '', '\u2013': '-', '\u2014': '-', '\u2212': '-', '\u223c': '~', '\u200b': '', '\ufeff': '', '\u3000': ' ', '\u2666': '', '\u25c6': '', '\u2605': '', '\u3002': '. '}
def clean(s):
    s = html.unescape(re.sub(r'<sup>\s*2\s*</sup>', '\u00b2', s)); s = re.sub(r'<br\s*/?>|</p>|</div>|</li>', '\n', s); s = html.unescape(re.sub(r'<[^>]+>', '', s))
    for a, b in LIG.items(): s = s.replace(a, b)
    return '\n'.join(x for x in (re.sub(r'\s+', ' ', y).strip() for y in s.split('\n')) if x)
def table(t):
    """rows with rowspan / colspan resolved"""
    g = {}; r = -1
    for tr in re.findall(r'<tr\b.*?</tr>', t, re.S | re.I):
        r += 1; c = 0
        for at, td in re.findall(r'<t[dh]\b([^>]*)>(.*?)</t[dh]>', tr, re.S | re.I):
            while (r, c) in g: c += 1
            rs, cs = (int((re.search(k + r'\s*=\s*"?(\d+)', at) or [0, 1])[1]) for k in ('rowspan', 'colspan'))
            v = clean(td).replace('\n', ' / ')
            for i in range(min(rs, 60)):
                for j in range(min(cs, 20)): g[r + i, c + j] = v
            c += cs
    if not g: return []
    R = max(k[0] for k in g) + 1; C = max(k[1] for k in g) + 1
    return [x for x in ([g.get((i, j), '') for j in range(C)] for i in range(R)) if any(x)]
def parse(s):
    s = re.sub(r'<(script|style|svg|noscript)\b.*?</\1>|<!--.*?-->', '', s, flags=re.S | re.I); o = {}
    i = s.find('<h2', s.find('ProductPic')); top = s[:i]; rest = s[i:]
    o['code'] = clean(re.search(r'<h2[^>]*>(.*?)</h2>', rest, re.S)[1]); m = re.search(r'<h1[^>]*>(.*?)</h1>', rest, re.S); o['title'] = clean(m[1])
    o['photos'] = list(dict.fromkeys(re.findall(r'https://ref\.prokits\.com\.tw/ProductPic/[^"\'\s<>]+', top)))
    b = rest[m.end():]; j = b.find('SearchProducts'); k = b.find('modal-info'); a = b[:min(x for x in (j, k, len(b)) if x > 0)]
    o['intro'] = clean(re.sub(r'<(a|img)\b[^>]*>', '', a)).split('\n') if clean(a) else []
    f = b[k:] if k > 0 else b; q = re.search(r'</ul>', f); f = f[q.end():] if q else f
    e = re.search(r'Shipping Instructions|\u51fa\u8ca8\u8cc7\u8a0a|\u51fa\u8ca8\u8aaa\u660e|Product Inquiry|\u7522\u54c1\u8a62\u554f', f); body, tail = (f[:e.start()], f[e.start():]) if e else (f, '')
    o['detail'] = list(dict.fromkeys(re.findall(r'https?://ref\.prokits\.com\.tw/ProductPic/[^"\'\s<>]+', body)))
    o['files'] = [[clean(x), y] for x, y in re.findall(r'<td[^>]*>((?:(?!</td>).)*?)</td>(?:(?!<tr).)*?href="(https://www\.proskit\.com/Files/\d+)"', body, re.S)]
    o['video'] = list(dict.fromkeys(re.findall(r'https?://(?:www\.)?(?:youtube\.com|youtu\.be|v\.youku|player\.youku)[^"\'\s<>]+', body)))
    ts = [t for t in re.findall(r'<table\b.*?</table>', body, re.S | re.I) if '/Files/' not in t]; o['tables'] = [t for t in map(table, ts) if t]
    x = body
    for t in re.findall(r'<table\b.*?</table>', body, re.S | re.I): x = x.replace(t, '\n')
    o['feats'] = [y for y in clean(re.sub(r'<li\b[^>]*>', '\n', x)).split('\n') if y]
    p = [table(t) for t in re.findall(r'<table\b.*?</table>', tail, re.S | re.I)][:1]; o['ship'] = {r[0]: r[1] for r in p[0] if len(r) > 1} if p else {}
    return o
if __name__ == '__main__':
    D = {}; bad = []
    for f in sorted(glob.glob(W + '/pages/*.html')):
        s, l = os.path.basename(f)[:-5].rsplit('.', 1)
        try: D.setdefault(s, {})[l] = parse(open(f, encoding='utf-8').read())
        except Exception as e: bad.append((s, l, repr(e)))
    json.dump(D, open(W + '/models.json', 'w'), ensure_ascii=False); c = collections.Counter()
    for s, d in D.items():
        e = d.get('en') or {}; c['models'] += 1; c['with table'] += bool(e.get('tables')); c['with feats'] += bool(e.get('feats')); c['nothing'] += not (e.get('tables') or e.get('feats') or e.get('intro')); c['photos %d' % min(len(e.get('photos', [])), 5)] += 1; c['files'] += bool(e.get('files'))
    print(dict(c), bad[:10])
