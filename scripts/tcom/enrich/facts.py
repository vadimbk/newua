#!/usr/bin/env python3
"""facts.py <work dir>: facts of every Tcom card (upc "EMT-<code>", one code only) -> <work dir>/facts.json, stats on stdout.
Read-only, no LLM, no DB. Same layout as scripts/gi_enrich/facts.py, so that build.py works the same way.

Inputs: <W>/dump_ls_0.json (cards before the job), <W>/dump_new.json (optional: new products of new.php, flagged "new"),
        <W>/brands_ls.json (manufacturer id -> name), <W>/skip_brands.txt (optional: manufacturer ids already enriched by brand),
        save/tcom/content/pages.jsonl (cables.kiev.ua RU+UK pages, tcom_pages_parse.py), save/tcom/tgpages/<code>.html.gz (tcom-group.com, RU),
        <W>/photos.json (optional: code -> cleaned gallery files of fuse7/fuse8, photos.py).
Supplier traps (memory note on Tcom): RU and UK characteristic tables are sorted alphabetically, so the rows pair by co-occurrence over
all pages, not by position; every description ends with a sales paragraph (cut by tcom_pages_parse.py, and here for tcom-group);
characteristics, kit and purpose also stand in the description text."""
import gzip, html, json, os, re, sys, collections, difflib

W = sys.argv[1]
ROOT = '/var/www/ls.radio-shop.com.ua'
J = lambda p: json.load(open(os.path.join(W, p)))
dump = J('dump_ls_0.json')
if os.path.exists(os.path.join(W, 'dump_new.json')):
    dump.update(J('dump_new.json'))
brands = J('brands_ls.json')
skip = set(open(os.path.join(W, 'skip_brands.txt')).read().split()) if os.path.exists(os.path.join(W, 'skip_brands.txt')) else set()
photos = J('photos.json') if os.path.exists(os.path.join(W, 'photos.json')) else {}
pages = {}
for l in open(os.path.join(ROOT, 'save/tcom/content/pages.jsonl'), encoding='utf-8'):
    p = json.loads(l); pages[p['code'].upper()] = p

# supplier RU name -> UK name by co-occurrence (copy of tcom_attrs_build.py, 2026-12-20)
cr, cu, co = collections.Counter(), collections.Counter(), collections.Counter()
for p in pages.values():
    r, u = {x for x, _ in p['attrs_ru']}, {x for x, _ in p['attrs_uk']}
    cr.update(r); cu.update(u); co.update((x, y) for x in r for y in u)
fold = lambda t: t.lower().translate(str.maketrans('\u0456\u0457\u0454\u044b\u044d\u0451', '\u0438\u0438\u0435\u0438\u0435\u0435'))
PAIR = {}
for (x, y), n in co.items():
    s = n * n / (cr[x] * cu[y]) + 0.5 * difflib.SequenceMatcher(None, fold(x), fold(y)).ratio()
    if s > PAIR.get(x, (0, ''))[0]:
        PAIR[x] = (s, y)

KITHEAD = re.compile(r'^\s*(комплектация|комплектація|комплект поставки|комплект постачання|в комплекте|в комплекті|у комплекті|в комплект входит|до комплекту входить|комплект включает|комплект містить)\b[^:]{0,30}:?\s*(.*)$', re.I)
HEAD = re.compile(r'^\s*[A-ZА-ЯЁІЇЄҐ][^:.!?]{2,60}:?\s*$')
BUL = re.compile('^\\s*[\u00b7\u2022\\-\u2013\u2014*\u2714\u25cf\u25aa]\\s*')


def kit_from_text(t):
    """items of the supplier kit: a heading line and the bullet or short lines below it, or an inline "В комплекте: a, b, c" """
    L = [l.strip() for l in (t or '').split('\n')]
    for i, l in enumerate(L):
        m = KITHEAD.match(l)
        if not m:
            continue
        rest = m.group(2).strip(' .')
        if rest:
            return [x.strip(' .') for x in re.split(r'[;,](?![^()]*\))', rest) if x.strip(' .')]
        items = []
        for x in L[i + 1:]:
            if not x:
                if items: break
                continue
            if not BUL.match(x) and (HEAD.match(x) and x.endswith(':') or len(x) > 120):
                break
            items.append(BUL.sub('', x).strip(' .;'))
            if len(items) > 30: break
        return [x for x in items if x]
    return []


def tg_page(code):
    f = os.path.join(ROOT, 'save/tcom/tgpages', code.replace('/', '_') + '.html.gz')
    if not os.path.exists(f):
        return None
    s = gzip.open(f, 'rt', encoding='utf-8', errors='replace').read()
    out = {'photos': list(dict.fromkeys(re.findall(r'class="thumbnail"[^>]*href="https://i\.nexo\.com\.ua/([^?"]+)', s)))}
    i = s.find('id="tab-description"'); j = s.find('id="tab-specification"')
    if i > 0:
        d = s[s.find('>', i) + 1:j if j > i else i + 20000]
        d = re.sub(r'<(br|/p|/li|/h\d|/div|/tr)[^>]*>', '\n', d, flags=re.I)
        d = html.unescape(re.sub(r'<[^>]+>', ' ', d))
        d = '\n'.join(re.sub(r'[ \t\xa0]+', ' ', x).strip() for x in d.split('\n'))
        d = re.split(r'\n\s*(Общие|Запросить цену|Написать отзыв)\b', d)[0]
        d = re.split(r'Для покупателей интернет[ -]магазина', d)[0]
        out['text_ru'] = re.sub(r'\n{3,}', '\n\n', d).strip()
    m = re.search(r'Производитель:\s*(?:<[^>]+>\s*)*<a[^>]*>([^<]+)', s)
    out['vendor'] = html.unescape(m.group(1)).strip() if m else ''
    return out


out, st = {}, collections.Counter()
for pid, c in dump.items():
    m = re.fullmatch(r'\s*EMT-(\S+)\s*', c['upc'])
    if not m:
        st['skipped: composite upc'] += 1; continue
    if c['manufacturer_id'] in skip:
        st['skipped: brand enriched before'] += 1; continue
    code = m.group(1)
    f = {'status': c['status'], 'upc': c['upc'], 'brand': brands.get(c['manufacturer_id'], ''), 'name': c['name'], 'codes': [code],
         'old_attrs': [[a[0], int(a[1]), a[2], a[3]] for a in c['attrs'] if a[4] != '0'], 'old_desc': c['desc']}
    if c.get('new'):
        f['new'] = 1
    p = pages.get(code.upper())
    if p:
        ru, uk = p['attrs_ru'], dict(p['attrs_uk'])
        pr, pu = [], []
        for n, v in ru:                                   # pair the two tables; a RU row without its UK twin keeps the RU text (build.py reports it)
            un = PAIR.get(n, (0, ''))[1]
            pr.append([n, [v]]); pu.append([un, [uk[un]]] if un in uk else [n, [v]])
        f['site'] = {'ru': {'chars': pr, 'text': p['text_ru'], 'kit': [], 'name': p['name_ru']},
                     'uk': {'chars': pu, 'text': p['text_uk'], 'kit': [], 'name': p['name_uk'], 'vendor': [p['brand']] if p['brand'] else [], 'photos': []}}
        kr, ku = kit_from_text(p['text_ru']), kit_from_text(p['text_uk'])
        if kr:
            f['site']['kit_text'] = [kr, ku if len(ku) == len(kr) else []]
    t = tg_page(code)
    if t:
        f['tg'] = t
    if code in photos:
        f['photos'] = photos[code]
    out[pid] = f
    st['cards'] += 1; st['cables page'] += bool(p); st['tcom-group page'] += bool(t); st['no supplier page'] += not p and not t
    st['cables chars rows'] += len(p['attrs_ru']) if p else 0
    st['kit in supplier text'] += bool(p and f['site'].get('kit_text'))
    st['kit RU/UK same length'] += bool(p and f['site'].get('kit_text') and f['site']['kit_text'][1])
    st['tcom-group text'] += bool(t and t.get('text_ru'))
    st['cleaned photos'] += len(photos.get(code, []))
json.dump(out, open(os.path.join(W, 'facts.json'), 'w'), ensure_ascii=False)
for k, v in st.items():
    print('%-32s %s' % (k, v))
