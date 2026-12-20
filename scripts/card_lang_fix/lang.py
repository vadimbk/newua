"""Word-level RU/UK detector built from the catalogue itself. Marker word = frequent in one language field, (almost) absent in the other."""
import json, re, html, collections, os
D = os.path.dirname(os.path.abspath(__file__)) + '/data/'
W = re.compile(r"[а-яіїєґё]+(?:['\u2019\u02bc][а-яіїєґё]+)*", re.I)
RU = re.compile('[ыэъё]', re.I); UK = re.compile('[іїєґ]', re.I)
txt = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()
words = lambda t: [w.lower() for w in W.findall(t or '')]
def build():
    listed = {l.split('\t')[0] for l in open(D + '../list.tsv')}
    c = {'2': collections.Counter(), '3': collections.Counter()}
    for l in open(D + 'all_prod.jsonl', encoding='utf8'):
        r = json.loads(l)
        if str(r['i']) in listed: continue
        c[str(r['l'])].update(set(words(r['n'] + ' ' + txt(r['d']))))
    a, b = c['2'], c['3']; m = {}
    for w in set(a) | set(b):
        if len(w) < 3: continue
        x, y = a[w], b[w]
        if RU.search(w) and not UK.search(w): m[w] = 'ru'
        elif UK.search(w) and not RU.search(w): m[w] = 'uk'
        elif x >= 4 and y <= x * .12: m[w] = 'ru'
        elif y >= 4 and x <= y * .12: m[w] = 'uk'
    json.dump(m, open(D + 'markers.json', 'w'), ensure_ascii=False)
    return m
def load():
    p = D + 'markers.json'
    return json.load(open(p)) if os.path.exists(p) else build()
def score(t, m):
    """(ru words, uk words) of a text"""
    c = collections.Counter(m.get(w) or ('ru' if RU.search(w) and not UK.search(w) else 'uk' if UK.search(w) and not RU.search(w) else None) for w in words(t)); return c['ru'], c['uk']

LOOK = str.maketrans('aceopxyikABCEHKMOPTXI', 'асеорхуікАВСЕНКМОРТХІ')
MIX = re.compile(r"[A-Za-zА-Яа-яіїєґёІЇЄҐЁ]{3,}")
def cyrfix(t):
    """Latin look-alike letters inside a Cyrillic word -> Cyrillic (word must have 2+ Cyrillic letters and become fully Cyrillic)"""
    def f(m):
        w = m.group(0)
        if not re.search('[A-Za-z]', w) or len(re.findall('[а-яіїєґё]', w)) < 2: return w
        z = w.translate(LOOK); return w if re.search('[A-Za-z]', z) else z
    return re.sub(r'(<[^>]+>|&[a-z]+;)|' + MIX.pattern, lambda m: m.group(0) if m.group(1) else f(m), t)
