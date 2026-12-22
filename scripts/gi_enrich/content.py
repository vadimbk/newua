#!/usr/bin/env python3
"""content.py <work dir> <out dir> <image root> [skip pids file]: cards.json (build.py) + texts.json (LLM, one per series) -> content.json for gi_enrich.php.
Text = LLM text + "Назначение" paragraph + "Комплектация" list (kit_purpose.add_blocks); photos converted to JPEG under
<image root>/catalog/product/Toptul/gi/ (existing files are never overwritten); main photo stays.
A new product (build.py "new", new.php): the first photo is the main one, and "create" carries what gi_enrich.php inserts besides the
content (new.json: upc, sku, price, stock, category, names, SEO keywords, meta; manufacturer from the supplier page)."""
import html, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from kit_purpose import add_blocks

W, OUT, IMG = sys.argv[1:4]
SKIP = set(open(sys.argv[4]).read().split()) if len(sys.argv) > 4 else set()     # cards already written (the approved trial)
C = {p: c for p, c in json.load(open(os.path.join(OUT, 'cards.json'))).items() if p not in SKIP}
S = json.load(open(os.path.join(OUT, 'series.json')))
FIX = {}
if os.path.exists(os.path.join(OUT, 'fix_rows.json')):     # [pid, RU name, UK name, RU, UK, new RU, new UK]: rows written earlier to delete or cut
    for r in json.load(open(os.path.join(OUT, 'fix_rows.json'))):
        FIX.setdefault(r[0], []).append(r[1:])
NEW = json.load(open(os.path.join(W, 'new.json'))) if os.path.exists(os.path.join(W, 'new.json')) else {}
T = json.load(open(os.path.join(OUT, 'texts.json')))
key_of = {p: k for k, ps in S.items() for p in ps}
FILL = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1:3] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'use_fill.tsv'), encoding='utf-8') if not l.startswith('#')}
DIR = 'catalog/product/Toptul/gi/'
os.makedirs(os.path.join(IMG, DIR), exist_ok=True)


def slug(s):
    t = str.maketrans({'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n',
                       'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'c', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ы': 'y',
                       'э': 'e', 'ю': 'yu', 'я': 'ya', 'і': 'i', 'ї': 'i', 'є': 'e', 'ґ': 'g', 'ь': '', 'ъ': ''})
    return re.sub(r'[^a-z0-9]+', '-', s.lower().translate(t)).strip('-')


def photo(src, code, n):
    dst = '%s%s-%d.jpg' % (DIR, slug(code), n)
    out = os.path.join(IMG, dst)
    if not os.path.exists(out):
        tmp = out + '.tmp.jpg'
        subprocess.run(['convert', src, '-background', 'white', '-flatten', '-strip', '-resize', '1600x1600>', '-quality', '88', tmp],
                       check=True, env={**os.environ, 'MAGICK_THREAD_LIMIT': '1'})
        os.rename(tmp, out)
    return dst


# photos first, in parallel (same names as photo())
jobs = [(os.path.join(W, f), c['codes'][0], n + 1) for c in C.values() for n, f in enumerate(c['photos'])]
with ThreadPoolExecutor(6) as ex:
    list(ex.map(lambda a: photo(*a), jobs))
O, miss = {}, []
for pid, c in C.items():
    t = T.get(key_of[pid])
    if not t:
        miss.append(pid); continue
    desc = {}
    fill = FILL.get(c['use'][0]) if c.get('use') and not (t.get('use_ru') and t.get('use_uk')) else None
    for l, k, u, i in (('2', 'ru', 'use_ru', 0), ('3', 'uk', 'use_uk', 1)):
        body = t[k].strip()
        use = (t.get(u) or '').strip() if c.get('use') else ''          # a sentence without tags of this card is not written
        if fill:
            use = fill[i]
        desc[l] = add_blocks(body, l, use, c['kit'][i] if c['kit'] else ())
    extra = [photo(os.path.join(W, f), c['codes'][0], n + 1) for n, f in enumerate(c['photos'])]
    O[pid] = {'desc': desc, 'attrs': c['attrs'], 'del_ids': c['del'], 'main': '', 'extra': extra}
    if pid in FIX:
        O[pid]['fix_rows'] = FIX[pid]
    if c.get('new'):
        if pid not in NEW:
            sys.exit('%s: new card without new.json' % pid)
        O[pid].update({'main': extra[0] if extra else '', 'extra': extra[1:], 'create': dict(NEW[pid], manufacturer=c['brand'])})
json.dump(O, open(os.path.join(OUT, 'content.json'), 'w'), ensure_ascii=False, indent=1)
print(len(O), 'cards,', sum(len(v['extra']) for v in O.values()), 'photos; without text:', miss)
