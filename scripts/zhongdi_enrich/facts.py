#!/usr/bin/env python3
"""facts.py <work dir>: every source of a Zhongdi card in one place -> facts.json: pid -> {name, old, db, maker, spare, arch, wst, tcom, rcs}; prints the coverage.
maker = china-zhongdi.com (API), arch = the old site of the maker (web archive), wst / tcom / rcs = the suppliers PW, EMT, RCS."""
import collections, glob, gzip, html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(H, '../../save/tcom/pages/ru/')
CYR = str.maketrans('\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425\u0430\u0435\u043e\u0440\u0441\u0445', 'ABEKMHOPCTXaeopcx')
key = lambda s: re.sub(r'[\s\-_/.()]+', '', s.translate(CYR).upper())
un = lambda s: html.unescape(html.unescape(s))
def md(h):
    h = re.sub(r'<(script|style|form).*?</\1>|<!--.*?-->', '', h, flags=re.S); h = re.sub(r'\s+', ' ', h)
    h = re.sub(r'</t[dh]>\s*', ' | ', h); h = re.sub(r'</tr>\s*', '\n', h); h = re.sub(r'<li[^>]*>', '\n- ', h); h = re.sub(r'<h\d[^>]*>', '\n## ', h); h = re.sub(r'</(?:p|h\d|li|table|ul|div)>|<br\s*/?>', '\n', h)
    h = un(re.sub(r'<[^>]+>', '', h)).replace('\u00a0', ' '); return re.sub(r'[ \t]+', ' ', re.sub(r'\n\s*(?:\n\s*)+', '\n', h)).strip()
JUNK = re.compile(r'(?i)(enquiry|inquiry|quotation|wholesale|OEM|ODM|request |your requirements|data-message|\[&|contact us|distributor)')
def clean(t):
    """packing tables and calls to buy leave the maker's text"""
    o = []; skip = 0
    for l in t.split('\n'):
        if l.startswith('##'): skip = bool(re.search(r'(?i)pack(ag|ing)|enquiry|verification|FAQ|frequently|request|related', l))
        if re.search(r'(?i)carton|/ctn|G\.?W\.?\s*\|', l): skip = 1
        if not skip and not JUNK.search(l): o.append(l)
    return '\n'.join(o)
S = {}; codes = collections.defaultdict(list)
for f in sorted(glob.glob(W + '/api/store*.json')):
    for x in json.load(open(f)):
        if x['sku'] in S: continue
        d = clean(un(x['name']) + '\n' + md(x['short_description']) + '\n' + md(x['description'])); S[x['sku']] = d
        head = ''
        for l in d.split('\n'):
            if '|' in l:
                for m in set(re.findall(r'\b(?:[BCDGN]\d{1,2}-\d+|7[89]-\d{4}\w?|88-\d{3}\w*)\b', l)): codes[m].append((x['sku'], head, l.strip()))
            else: head = l.strip()
AR = {}
for f in glob.glob(W + '/arch/*.html'):
    s = open(f, encoding='utf-8', errors='replace').read(); t = re.search(r'<title>(.*?)</title>', s, re.S)
    if not t: continue
    i = s.find('Product Description'); j = s.find('Related Products', i + 60); n = un(t[1]).split('-Ningbo')[0]
    b = md(s[i:j if j > 0 else i + 9000]).replace('Product Description', '').strip(); im = [u for u in re.findall(r'src="(/static/upload[^"]+|/upload[^"]+)"', s)]
    AR[os.path.basename(f)] = (n, b, im)
WS = {}
for f in glob.glob(W + '/wst/*.html'):
    s = open(f, encoding='utf-8', errors='replace').read(); m = re.search(r'"model": "([^"]+)"', s)
    if not m: continue
    n = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S); i = s.find('id="tab-description"'); j = s.find('id="tab-review"', i)
    b = re.sub(r'^id="[^>]*>\s*', '', md(s[i:j if j > 0 else i + 9000])); im = list(dict.fromkeys(re.findall(r'https://wst\.in\.ua/image/cache/catalog/[^"\s,]+-700x700\.\w+', s)))
    WS[key(m[1])] = (os.path.basename(f), un(re.sub('<[^>]+>', '', n[1])).strip() if n else '', b, im)
C = json.load(open(W + '/cards_ls_0.json')); M = {l.split('\t')[0]: l.rstrip('\n').split('\t') for l in open(W + '/match.tsv', encoding='utf-8')}
DI = {}
def js(m):
    try: return json.loads('"' + m.replace('\n', ' ').replace('\t', ' ') + '"')
    except ValueError: return m
def ld(s):
    """name, text and pictures of a distributor page"""
    n = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S); t = max((un(js(m)) for m in re.findall(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', s)), key=len, default='')
    t = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', t)); b = re.sub(r'\s+', ' ', un(re.sub('<[^>]+>', ' ', re.sub(r'<(script|style|svg).*?</\1>', '', s, flags=re.S)))); q = re.search(r'Technical parameters of(.*?)Reviews', b) or re.search(r'Product information "[^"]*"(.{40,1500}?)(?:Related links|Customer Reviews|Evaluations|Similar products|Customers also|$)', b)
    return un(re.sub('<[^>]+>', '', n[1])).strip() if n else '', (t[:1300] + (' / ' + q[1] if q else ''))[:2000], list(dict.fromkeys(re.findall(r'"image"\s*:\s*\[?\s*"([^"]+)"', s)))[:4]
if os.path.exists(W + '/dist.tsv'):
    for l in open(W + '/dist.tsv', encoding='utf-8'):
        f, u, k = l.rstrip('\n').split('\t'); f = W + '/dist/' + f
        if os.path.exists(f): DI[u] = (k.split(), ld(open(f, encoding='utf-8', errors='replace').read()))
F = {}; st = collections.Counter()
for p, c in C.items():
    o = dict(name=un(c['name']['2']), name_uk=un(c['name']['3']), upc=c['upc'], qty=c['quantity'], site=M[p][2], how=M[p][3], old=md(un(c['desc']['2'])), old_uk=md(un(c['desc']['3'])), db=[[a[2], un(a[3])] for a in c['attrs'] if a[1] == '2'])
    if M[p][2]: o['maker'] = S[M[p][2]]
    cs = [x for x in re.findall(r'\b(?:[BCDGN]\d{1,2}-\d+|7[89]-\d{4}\w?|88-\d{3}\w*)\b', o['name'].translate(CYR))]
    if cs: o['spare'] = [r for x in cs for r in codes.get(x, [])]
    mk = {key(x) for x in re.findall(r'\S+(?: \d+W\b)?', M[p][1])} | {key(M[p][1])}
    ar = [(n, b, im, f) for f, (n, b, im) in AR.items() if any(len(k) > 3 and re.search('(?<![A-Z0-9])' + re.escape(k) + '(?![0-9A-Z])', key(' '.join(re.findall(r'[A-Z]*-?\w+', n))) if 0 else n.upper().replace('-', '').replace(' KIT', 'KIT')) for k in mk)]
    if ar: o['arch'] = ar
    for x in re.split(r'[,;]\s*', c['upc']):
        m = re.match(r'\s*\d?PW-?\s*(.+)', x.strip(), re.I)
        if m and key(m[1]) in WS: o['wst'] = WS[key(m[1])]
    if 'wst' not in o:
        for k in mk:
            if len(k) > 3 and k in WS: o['wst'] = WS[k]
    for x in re.findall(r'EMT-?([\w-]+)', c['upc']):
        if os.path.exists(T + x + '.html.gz'):
            s = gzip.open(T + x + '.html.gz', 'rt', encoding='utf-8', errors='replace').read(); n = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
            i = s.find('id="tab-description"'); j = s.find('id="tab-review"', i); b = re.sub(r'^id="[^>]*>\s*', '', md(s[i:j if j > 0 else i + 9000])); b = re.sub(r'(?s)\u0414\u043b\u044f \u043f\u043e\u043a\u0443\u043f\u0430\u0442\u0435\u043b\u0435\u0439 \u0438\u043d\u0442\u0435\u0440\u043d\u0435\u0442.*?(?=\nid="tab-spec|\n\u0425\u0430\u0440\u0430\u043a\u0442|$)', '', b)
            im = list(dict.fromkeys(re.findall(r'https://cables\.kiev\.ua/image/[^"\s,]+', s))); o['tcom'] = (un(re.sub('<[^>]+>', '', n[1])).strip() if n else '', b, im); break
    f = W + '/rcsp/%s.html' % p
    if os.path.exists(f):
        s = open(f, encoding='utf-8', errors='replace').read(); n = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S); t = re.sub(r'\s+', ' ', un(re.sub('<[^>]+>', ' ', re.sub(r'<(script|style|svg).*?</\1>', '', s[n.start() if n else 0:], flags=re.S)))); q = re.search('(?:\u041e\u043f\u0438\u0441|\u0422\u0438\u043f)\\s*:(.*?)(?:\u0443 \u043d\u0430\u044f\u0432\u043d\u043e\u0441\u0442\u0456|\u043e\u0447\u0456\u043a\u0443\u0454\u0442\u044c\u0441\u044f|\u041f\u0456\u0434\u043f\u0438\u0441\u043a\u0430)', t); im = ['https://www.rcscomponents.kiev.ua' + u if u[0] == '/' else u for u in dict.fromkeys(re.findall(r'(?:src|href)="([^"]*/(?:img|image|photo|goods)[^"]*\.(?:jpe?g|png|webp))"', s[:60000]))]; o['rcs'] = (un(re.sub('<[^>]+>', '', n[1])).strip() if n else '', q[1].strip() if q else '', im)
    nk = {key(x) for x in re.findall(r'(?:ZD|DZ)[\s-]*\d+[A-Z]*(?:-\d+[A-Z]?)?|\b[BCDGN]\d{1,2}-\d+\b|\b7[89]-\d{4}', o['name'].translate(CYR))}; di = [(r[0], r[1], r[2], u) for u, (k, r) in DI.items() if nk & set(k) and r[0]]
    if di: o['dist'] = di[:3]
    for k in ('maker', 'spare', 'arch', 'wst', 'tcom', 'rcs', 'dist'): st[k] += bool(o.get(k))
    st['none'] += not any(o.get(k) for k in ('maker', 'spare', 'arch', 'wst', 'tcom', 'rcs', 'dist')); F[p] = o
json.dump(F, open(W + '/facts.json', 'w'), ensure_ascii=False); print(len(F), dict(st), 'archive pages', len(AR), 'wst', len(WS))
print('NONE', [(p, o['name'][:60], o['upc']) for p, o in F.items() if not any(o.get(k) for k in ('maker', 'spare', 'arch', 'wst', 'tcom', 'rcs', 'dist'))])
