#!/usr/bin/env python3
"""content.py <work dir> <out dir> <image root> [pids file]: cards.json (build.py) + texts.json (LLM, one per series) -> <out>/content.json
for tcom_enrich.php. Text = our cleaned text (build.py body) or the LLM text when the card has one, then "Назначение" paragraph,
"Комплектация" list (kit_purpose.add_blocks) and "Упаковка" paragraph (pack rows, Vadym 2026-12-22: packaging is text, not an attribute).
Photos: cleaned supplier photos (photos.json) go to the gallery as JPEG under <image root>/catalog/product/Tcom/gal/ with new names
(<code>_g<n>.jpg; existing files are never overwritten); the main photo stays. main_fix.tsv (pid, file of fin7) replaces a watermarked
main photo with its cleaned copy under a new name (<code>_m.jpg), so browsers do not keep the old picture."""
import html, json, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
from kit_purpose import add_blocks, phrases, phrase, use_text
PH = phrases()

W, OUT, IMG = sys.argv[1:4]
ONLY = set(open(sys.argv[4]).read().split()) if len(sys.argv) > 4 else None
ROOT = '/var/www/ls.radio-shop.com.ua'
C = {p: c for p, c in json.load(open(os.path.join(OUT, 'cards.json'))).items() if not ONLY or p in ONLY}
S = json.load(open(os.path.join(OUT, 'series.json')))
T = {}
for f in sorted(os.listdir(OUT)):
    if f == 'texts.json' or re.match(r'texts_b\d+\.json$', f): T.update(json.load(open(os.path.join(OUT, f))))
import glob
for p in sorted(glob.glob(os.path.join(OUT, '*', 'texts.json')) + glob.glob(os.path.join(OUT, 'llm', 'b*', 'texts.json'))):
    T.update(json.load(open(p)))
MAINFIX = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open(os.path.join(W, 'main_fix.tsv')) if l.strip() and not l.startswith('#')} \
    if os.path.exists(os.path.join(W, 'main_fix.tsv')) else {}
key_of = {p: k for k, ps in S.items() for p in ps}
CREATE = json.load(open(os.path.join(W, 'create.json'))) if os.path.exists(os.path.join(W, 'create.json')) else {}
NEWMAIN = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open(os.path.join(W, 'new_main.tsv')) if l.strip() and not l.startswith('#')} \
    if os.path.exists(os.path.join(W, 'new_main.tsv')) else {}           # pid -> cleaned file to use as the main photo of a new card
TFIX = [l.rstrip('\n').split('\t')[:2] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'text_fix.tsv'), encoding='utf-8')
        if not l.startswith('#') and '\t' in l]
for v in T.values():                        # hand fixes of LLM answers (text_fix.tsv)
    for a, b in TFIX:
        v['ru'] = v['ru'].replace(a, b); v['uk'] = v['uk'].replace(a, b)
FILL = {}                                   # use_fill.tsv: purpose value RU, UK -> phrase after "Подходит"/"Підходить" (read by hand)
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'use_fill.tsv')):
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'use_fill.tsv'), encoding='utf-8'):
        c4 = l.rstrip('\n').split('\t')
        if not l.startswith('#') and len(c4) >= 4: FILL[(c4[0], c4[1])] = (c4[2], c4[3])
NOUSE = []
DIR = 'catalog/product/Tcom/gal/'
os.makedirs(os.path.join(IMG, DIR), exist_ok=True)


def fn(code):
    return re.sub(r'[^A-Za-z0-9.+-]', '_', code)


def photo(src, dst):
    out = os.path.join(IMG, dst)
    if not os.path.exists(out):
        tmp = out + '.tmp.jpg'
        subprocess.run(['convert', src, '-background', 'white', '-flatten', '-strip', '-quality', '90', tmp], check=True,
                       env={**os.environ, 'MAGICK_THREAD_LIMIT': '1'})
        os.rename(tmp, out)
    return dst


def pack_block(pack, l):
    if not pack: return ''
    t = '. '.join(re.sub(r'\s+', ' ', html.unescape(x[0 if l == '2' else 1])).strip().rstrip('.') for x in pack) + '.'
    return '\n<h2>%s</h2>\n<p>%s</p>' % ({'2': 'Упаковка', '3': 'Пакування'}[l], html.escape(t[:1].upper() + t[1:], quote=False))


O, miss = {}, []
for pid, c in C.items():
    t = T.get(key_of.get(pid)) if c['llm'] else None
    if c['llm'] and not t:
        miss.append(pid); continue
    desc = {}
    for i, (l, k, u) in enumerate((('2', 'ru', 'use_ru'), ('3', 'uk', 'use_uk'))):
        body = t[k].strip() if t else c['body'][i]
        use = ''
        if c['use']:                                    # a known purpose value -> a sentence through the reviewed phrases
            f = FILL.get((c['use'][0], c['use'][1])) or phrase(PH, c['use'][0], c['use'][1])
            if f and f[i] != '-': use = use_text(f[i], l, html.unescape(c['name'].get(l, '')))
            elif not f and i == 0: NOUSE.append((pid, c['use'][0], c['use'][1]))
        if not use and t: use = (t.get(u) or '').strip()
        use = use[:1].upper() + use[1:] if use else ''
        if use and not use.endswith('.'): use += '.'
        desc[l] = add_blocks(body, l, use, c['kit'][i] if c['kit'] else ()) + pack_block(c.get('pack'), l)
    if c.get('new') and pid not in MAINFIX and c['photos']:                    # a new card: the first cleaned photo (or new_main.tsv) is the main one
        MAINFIX[pid] = NEWMAIN.get(pid) or c['photos'][0]
    gal = [f for f in c['photos'] if f != MAINFIX.get(pid)]                     # the cleaned main photo is not repeated in the gallery
    extra = [photo(os.path.join(ROOT, f), '%s%s_g%d.jpg' % (DIR, fn(c['code']), n + 1)) for n, f in enumerate(gal)]
    main = photo(os.path.join(ROOT, MAINFIX[pid]), '%s%s_m.jpg' % (DIR, fn(c['code']))) if pid in MAINFIX else ''
    NOATTR = re.compile(r'^(назначение|применение|комплектация|комплект поставки|в комплекте)', re.I)   # purpose and kit live in the text only
    O[pid] = {'desc': desc, 'attrs': [r[:4] for r in c['add'] if not NOATTR.match(r[0].strip())], 'del_ids': c['del'], 'main': main, 'extra': extra}
    if c.get('new'):                                                            # new.php: the product is created by tcom_enrich.php
        if pid not in CREATE: raise SystemExit('%s: new card without a create block (create.json of new.php)' % pid)
        O[pid]['create'] = dict(CREATE[pid], status=1 if main else 0)          # no cleaned photo yet: created switched off
json.dump(O, open(os.path.join(OUT, 'content.json'), 'w'), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, 'use_todo.tsv'), 'w') as g:      # purpose values without a phrase: their cards get no purpose block yet
    for x in NOUSE: g.write('\t'.join(x) + '\n')
if NOUSE: print('purpose values without a phrase (use_fill.tsv):', len(NOUSE))
print(len(O), 'cards,', sum(len(v['extra']) for v in O.values()), 'gallery photos,', sum(bool(v['main']) for v in O.values()), 'main photos replaced; without text:', len(miss))
