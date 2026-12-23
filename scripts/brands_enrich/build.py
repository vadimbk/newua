#!/usr/bin/env python3
"""build.py <run dir> [<run dir> ...] -> <first run dir>/content.json + check.tsv.
Reads <run>/jobs.json and <run>/b*/answers.json (answers of the content agents), checks every answer by script and builds
the content of scripts/tcom/enrich/tcom_enrich.php: {pid: {desc: {2, 3}, attrs, del_ids, main, extra}}.
A card with a blocking problem (number not in the source, lost number, kit not allowed, banned word) is left out and listed in
check.tsv with the reason; conflicts of the answers are listed there too. Photo picks: match/photo_pick.tsv (pid, file numbers)."""
import json, re, sys, html, glob, os
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
runs = sys.argv[1:]
ALLOW = set()
for r in runs:
    if os.path.exists(r + '/allow.txt'):
        ALLOW |= set(open(r + '/allow.txt').read().split())  # numbers written as words on the page, checked by hand
J, A = {}, {}
for r in runs:
    J.update(json.load(open(r + '/jobs.json')))
    for f in sorted(glob.glob(r + '/b*/answers.json')):
        A.update(json.load(open(f)))
D = json.load(open(B + 'dump_before.json'))
PICK = {}
if os.path.exists(B + 'match/photo_pick.tsv'):
    for l in open(B + 'match/photo_pick.tsv'):
        f = l.split()
        if f:
            PICK[f[0]] = f[1:]

def nfmt(x):
    t = ('%.6f' % x).rstrip('0').rstrip('.')
    return t.lstrip('0') or '0' if not t.startswith('0.') else t[1:]

def nums(s, conv=False):
    s = html.unescape(str(s))
    # "10 000 циклов" is one number; not "UL1007 150mm" (a code, then a length)
    s = re.sub(r'(?<![\w.,])\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?![\d.,])', lambda m: re.sub(r'\s', '', m.group(0)), s)
    s = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s) if conv else s
    s = s.replace(',', '.')
    out = set()
    for n in re.findall(r'\d+(?:\.\d+)?', s):
        x = float(n); out.add(nfmt(x))
        if conv:
            out |= {nfmt(x * 10), nfmt(x * 100), nfmt(x * 1000)}
    return out

SECT = re.compile(r'<h2>([^<]+)</h2>\s*(.*?)(?=<h2>|$)', re.S)
HEAD = {'2': ('Назначение', 'Комплектация', 'Упаковка'), '3': ('Призначення', 'Комплектація', 'Пакування')}
BAN = re.compile(r'наявн|повинн|лучший|незаменим|высокое качество|отличный выбор|(?<![а-яё])купить|в нашем магазине|[\u2018\u2019\u201c\u201d\u00ab\u00bb\u2013\u2014]', re.I)

def split_desc(t):
    t = html.unescape(t or '')
    i = t.find('<h2>')
    prose, rest = (t, '') if i < 0 else (t[:i], t[i:])
    return prose.strip(), {h.strip(): body.strip() for h, body in SECT.findall(rest)}

def ul(items):
    return '<ul>\n' + '\n'.join('<li>%s</li>' % html.escape(x, quote=False) for x in items) + '\n</ul>'

out, rep = {}, []
for pid, job in J.items():
    a = A.get(pid)
    if not a:
        rep.append((pid, 'NO ANSWER', '')); continue
    src_n = nums(json.dumps(job['src'], ensure_ascii=False), True) | nums(job['name'], True) | nums(job['cur_text_ru'], True) | nums(job['cur_text_uk'], True)
    cur = {r[0]: r for r in job['cur_attrs']}
    cur_n = set()
    for r in job['cur_attrs']:
        cur_n |= nums(r[3]) | nums(r[4])
    prob = []
    attrs = a.get('attrs', [])
    names = [x[0] for x in attrs]
    if len(names) != len(set(names)):
        prob.append('duplicate names ' + ', '.join(sorted({n for n in names if names.count(n) > 1})))
    fin_n = set()
    for x in attrs:
        if len(x) != 4 or not all(isinstance(v, str) and v.strip() for v in x):
            prob.append('bad row %r' % (x,)); continue
        fin_n |= nums(x[2]) | nums(x[3])
        new = nums(x[2]) | nums(x[3]) | nums(x[0])
        miss = new - src_n - cur_n - {'1', '2', '3', '0'}
        if miss and pid not in ALLOW:
            prob.append('numbers not in source: %s in %s=%s' % (' '.join(sorted(miss)), x[0], x[2]))
        if nums(x[2]) != nums(x[3]):
            prob.append('RU/UK numbers differ: %s=%s | %s' % (x[0], x[2], x[3]))
    fin_n |= nums(' '.join(a.get('kit_ru', [])))
    name_n = nums(job['name'])  # a number only in the name is reported, not blocked
    dels = [int(i) for i in a.get('del_ids', [])]
    for i in dels:
        if i not in cur:
            prob.append('del id %s not on card' % i); continue
        lost = (nums(cur[i][3]) | nums(cur[i][4])) - fin_n - nums(a.get('text_ru', ''))
        if lost and not lost - name_n:
            rep.append((pid, 'only in name', '%s=%s' % (cur[i][1], cur[i][3])))
        if lost - name_n:
            prob.append('lost numbers %s of %s=%s' % (' '.join(sorted(lost)), cur[i][1], cur[i][3]))
    keep_ids = set(cur) - set(dels)
    kept = {(cur[i][1], cur[i][3]) for i in keep_ids}
    for i in keep_ids:
        if not any(x[0] == cur[i][1] for x in attrs):
            prob.append('row %s=%s neither kept nor deleted' % (cur[i][1], cur[i][3]))
    kr, ku = a.get('kit_ru', []), a.get('kit_uk', [])
    if len(kr) == 1 and len(ku) == 1:
        kr, ku = [], []  # the product itself is no kit
    if (kr or ku) and not job['src']['kit_allowed']:
        prob.append('kit not allowed')
    if len(kr) != len(ku):
        prob.append('kit RU/UK length differs')
    tr, tu = a.get('text_ru', '').strip(), a.get('text_uk', '').strip()
    if bool(tr) != bool(tu):
        prob.append('text only in one language')
    old_rows = {tuple(r[1:]) for r in job['cur_attrs']}
    known = {r[1] for r in job['cur_attrs']} | {r[0] for r in job['cat_names']}  # names already in the DB
    for t in (tr, tu, ' '.join(kr), ' '.join(ku)) + tuple(' '.join(x if x[0] not in known else x[2:]) for x in attrs if tuple(x) not in old_rows):
        m = BAN.search(t)
        if m:
            prob.append('banned: ' + m.group(0)); break
    for t in (tr, tu):
        if t and re.search(r'<(?!/?(p|strong)>)', t):
            prob.append('tag not allowed in text')
    for c in a.get('conflicts', []):
        rep.append((pid, 'conflict', c))
    if prob:
        for p in prob:
            rep.append((pid, 'BLOCK', p))
        continue
    desc = {}
    for lg, t, kit in (('2', tr, kr), ('3', tu, ku)):
        prose, sec = split_desc(D[pid]['desc'].get(lg))
        h_use, h_kit, h_pack = HEAD[lg]
        body = t or prose
        if kit:
            sec[h_kit] = ul(kit)
        parts = [body]
        for h in (h_use, h_kit, h_pack):
            if sec.get(h):
                parts.append('<h2>%s</h2>\n%s' % (h, sec.pop(h)))
        for h, v in sec.items():
            parts.append('<h2>%s</h2>\n%s' % (h, v))
        desc[lg] = '\n'.join(parts)
    changed_desc = bool(tr or kr)
    extra = ['catalog/product/brands/%s_%s.jpg' % (pid, n) for n in PICK.get(pid, [])]
    add = [x for x in attrs if (x[0], x[2]) not in kept]
    if not (changed_desc or add or dels or extra):
        rep.append((pid, 'nothing new', '')); continue
    c = {'attrs': add, 'del_ids': dels, 'main': '', 'extra': extra}
    if changed_desc:
        c['desc'] = desc
    out[pid] = c
json.dump(out, open(runs[0] + '/content.json', 'w'), ensure_ascii=False, indent=1)
with open(runs[0] + '/check.tsv', 'w') as f:
    for r in rep:
        f.write('\t'.join(r) + '\t' + J.get(r[0], {}).get('name', '') + '\n')
from collections import Counter
print('jobs', len(J), 'answers', len(A), 'content', len(out), Counter(r[1] for r in rep))
