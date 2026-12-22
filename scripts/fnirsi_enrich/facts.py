#!/usr/bin/env python3
"""facts.py <work dir>: one facts bundle per card -> <dir>/bundles/<pid>.txt and bundles.json {pid: {model, group, sources}}.
Sources, maker first: fnirsi.com (Shopify products.json, English: intro, features, spec rows, package list), fnirsi.cn product page
(Chinese: intro, advantages, 产品参数), the fnirsi.cn user manual PDF (pdftotext: spec and packing list windows), RCS page for old
models (secondary), and our own card (RU text and attributes) as it is now. Cards of one model + variant share one group."""
import html, json, os, re, sys

W = sys.argv[1]
P = {p['handle']: p for p in json.load(open(W + '/com/products.json'))['products']}
CN = json.load(open(W + '/cn_pages.json'))
D = json.load(open(W + '/dump_ls_first.json'))
os.makedirs(W + '/bundles', exist_ok=True)
sp = lambda s: re.sub(r'[ \t\u00a0\u3000]+', ' ', s).strip()


def html_text(b):
    """maker HTML -> compact text: headings '## ', list items '- ', spec rows 'name: value', table rows 'a | b'; images dropped"""
    b = re.sub(r'(?s)<(script|style|picture|svg)[^>]*>.*?</\1>', '', b or '')
    b = re.sub(r'<img[^>]*>', '', b)
    b = re.sub(r'(?s)<div class="spec-title">(.*?)</div>\s*<div class="spec-desc">(.*?)</div>', lambda m: '\n' + m.group(1) + ': ' + m.group(2) + '\n', b)
    b = re.sub(r'(?s)<tr[^>]*>(.*?)</tr>', lambda m: '\n' + ' | '.join(sp(re.sub(r'<[^>]+>', ' ', c)) for c in re.findall(r'(?s)<t[dh][^>]*>(.*?)</t[dh]>', m.group(1))) + '\n', b)
    b = re.sub(r'(?s)<h[1-6][^>]*>(.*?)</h[1-6]>', lambda m: '\n## ' + re.sub(r'<[^>]+>', '', m.group(1)) + '\n', b)
    b = re.sub(r'<li[^>]*>', '\n- ', b)
    b = re.sub(r'<br\s*/?>|</(p|div|li|ul|ol)>', '\n', b)
    b = html.unescape(re.sub(r'<[^>]+>', '', b))
    out = []
    for l in b.split('\n'):
        l = sp(l)
        if l and l not in ('-', '## '): out.append(l)
    return '\n'.join(out)


def cn_text(h):
    """fnirsi.cn page -> the product block (between the 2nd 产品简介 and 系列对比)"""
    h = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', '', h)
    t = html.unescape(re.sub(r'<[^>]+>', '\n', h))
    L = [sp(x) for x in t.split('\n') if sp(x)]
    i = [k for k, x in enumerate(L) if x == '产品简介']
    if len(i) < 2: return ''
    s = i[1]; e = next((k for k in range(s, len(L)) if L[k] == '系列对比'), min(len(L), s + 150))
    head = L[max(0, i[0] - 12):i[0] - 4]  # model, title and 3 key numbers above the tabs
    return '\n'.join(head + ['---'] + L[s:e])


def pdf_text(pg):
    """manual windows: overview, spec table, packing list; table of contents skipped"""
    out = []
    for k in range(4):
        f = '%s/pdftxt/%s_%d.txt' % (W, pg, k)
        if not os.path.exists(f): continue
        L = [sp(x) for x in open(f, encoding='utf-8', errors='ignore').read().split('\n')]
        L = [x for x in L if x]
        if sum(len(x) for x in L) < 400: continue
        keep = set()
        for n, x in enumerate(L):
            if n < 25 and re.search(r'\d+\s*$', x): continue  # contents lines "三、技术规格 06"
            if re.search(r'技术规格|技术指标|技术参数|规格参数|产品参数|基本参数|Specifications', x): keep.update(range(n, n + 110))
            elif re.search(r'装箱清单|包装清单|配件清单|产品清单|标准配件|配件列表|Packing List|Package', x, re.I): keep.update(range(n, n + 22))
            elif re.search(r'产品简介|概述|产品介绍', x): keep.update(range(n, n + 14))
        t = '\n'.join(L[n] for n in sorted(keep) if n < len(L))
        out.append(t[:9000])
    return '\n\n'.join(out)


def card_text(p):
    d = html.unescape(html.unescape(p['desc'].get('2', '')))
    d = re.sub(r'(?s)<style.*?</style>', '', d)
    d = re.sub(r'<li[^>]*>', '\n- ', d); d = re.sub(r'<h\d[^>]*>', '\n## ', d); d = re.sub(r'<br\s*/?>|</(p|div|li|tr|h\d)>', '\n', d)
    d = re.sub(r'</t[dh]>', ' | ', d)
    d = html.unescape(re.sub(r'<[^>]+>', '', d))
    return '\n'.join(sp(x) for x in d.split('\n') if sp(x))


def card_attrs(p):
    r = {}
    for aid, lang, name, text in p['attrs']:
        r.setdefault(aid, {})[str(lang)] = (html.unescape(name), html.unescape(text))
    o = []
    for k, v in r.items():
        if '2' in v: o.append('%s: %s' % v['2'])
    return o


M = [l.rstrip('\n').split('\t') for l in open(W + '/match.tsv') if not l.startswith('#')]
RCS = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open(W + '/rcs/urls.tsv')}
rcs_key = {'902766': 'FNC88', '7792736': 'DSO138', '7804399': 'LCR-T7', '7806791': '211380'}
meta = {}
for pid, model, handle, variant, cnp, name in M:
    p = D[pid]; parts = []
    parts.append('### OUR CARD %s (product_id %s)\nName RU: %s\nName UK: %s' % (model, pid, html.unescape(p['name']['2']), html.unescape(p['name'].get('3', ''))))
    src = []
    if handle:
        c = P[handle]
        v = [x['title'] for x in c['variants']]
        parts.append('### SOURCE fnirsi.com/products/%s (maker, English)\nTitle: %s\nVariants on the maker site: %s%s\n%s' % (
            handle, c['title'], '; '.join(v), ('\nTHIS CARD IS THE VARIANT: ' + variant) if variant else '', html_text(c['body_html'])))
        src.append('com:' + handle)
    if cnp:
        k = cnp.split('/')[1]; t = cn_text(CN[k])
        if t: parts.append('### SOURCE fnirsi.cn/product/%s (maker, Chinese)\n%s' % (k, t)); src.append('cn:' + k)
        pt = pdf_text(k.replace('.html', ''))
        if pt: parts.append('### SOURCE user manual of fnirsi.cn page %s (maker, Chinese; parts about specs, kit, overview)\n%s' % (k, pt)); src.append('pdf:' + k)
    if model == 'OLD':
        code = rcs_key.get(pid) or re.sub(r'\D', '', p['upc'].split(',')[-1] if 'RCS' in p['upc'].split(',')[-1].upper() else p['upc'].split(',')[0])
        for c in [code] + [re.sub(r'\D', '', x) for x in p['upc'].split(',')]:
            f = '%s/rcs/p_%s.html' % (W, c)
            if os.path.exists(f):
                h = open(f, encoding='utf-8', errors='ignore').read(); h = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', '', h)
                L = [sp(x) for x in html.unescape(re.sub(r'<[^>]+>', '\n', h)).split('\n') if sp(x)]
                i = next((n for n, x in enumerate(L) if x.startswith('Код товару')), None)
                if i is not None:
                    e = next((n for n in range(i, len(L)) if L[n].startswith('на замовлення') or L[n].startswith('у наявності') or L[n] == 'Кількість'), i + 40)
                    parts.append('### SOURCE rcscomponents.kiev.ua (supplier, secondary, Ukrainian)\n' + L[i - 1] + '\n' + '\n'.join(L[i:e]))
                    src.append('rcs:' + c)
                break
    parts.append('### OUR CARD TEXT NOW (RU)\n' + card_text(p))
    at = card_attrs(p)
    parts.append('### OUR CARD ATTRIBUTES NOW (RU)\n' + ('\n'.join(at) if at else '(none)'))
    open('%s/bundles/%s.txt' % (W, pid), 'w').write('\n\n'.join(parts) + '\n')
    meta[pid] = {'model': model, 'handle': handle, 'variant': variant, 'cn': cnp, 'src': src}
json.dump(meta, open(W + '/bundles.json', 'w'), ensure_ascii=False, indent=1)
sz = sorted((os.path.getsize('%s/bundles/%s.txt' % (W, k)), k) for k in meta)
print(len(meta), 'bundles; size min/median/max', sz[0][0], sz[len(sz) // 2][0], sz[-1])
print('no maker source:', [k for k in meta if not any(s.startswith(('com', 'cn')) for s in meta[k]['src'])])
