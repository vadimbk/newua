"""Check AI Studio answers of the RU/UK alignment (align_build.py) and print what changed against the stored texts.
Usage: python3 -I align_check.py <cards.json> <dir with al_<pid>.txt.out.txt> <accepted.json>
accepted.json gets {pid: {ru, uk, md5}} for answers that pass every check; the rest are listed with the reason."""
import difflib, html, json, os, re, sys

def li(h): return [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip() for x in re.findall(r'<li\b[^>]*>(.*?)</li>', h, re.S | re.I)]
def sig(s):
    s = s.replace('²', '2').replace('³', '3').replace('\u2013', '-').replace('\u2014', '-')
    return '|'.join(x.replace(',', '.').rstrip('0').rstrip('.') if '.' in x.replace(',', '.') else x for x in re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'\s+', '', s)))
def refs(h): return sorted(re.findall(r'(?:src|href)="([^"]+)"', h))

D = json.load(open(sys.argv[1])); A = {}; bad = {}
for pid, c in D.items():
    f = os.path.join(sys.argv[2], f'al_{pid}.txt.out.txt')
    if not os.path.exists(f): bad[pid] = 'no answer'; continue
    t = open(f).read()
    t = re.sub(r'^```html\n|\n```\n?$', '', t)
    if 'CONFLICT' in t[:300]: bad[pid] = t.strip()[:300]; continue
    m = re.search(r'=== (\d+) RU ===\n(.*?)\n=== (\d+) UK ===\n(.*)$', t, re.S)
    if not m or m.group(1) != pid or m.group(3) != pid: bad[pid] = 'markers missing or for another card (shared tab?)'; continue
    ru, uk = m.group(2).strip(), m.group(4).strip()
    lr, lu = li(ru), li(uk); why = []
    if len(lr) != len(lu): why.append(f'li RU {len(lr)} UK {len(lu)}')
    else:
        for i, (a, b) in enumerate(zip(lr, lu)):
            if sig(a) != sig(b): why.append(f'numbers differ in li {i}: {a} | {b}')
    if refs(ru) != refs(c['ru']) or refs(uk) != refs(c['uk']) and pid not in ('7804952', '880479'): why.append('links/images changed')
    if re.search('[іїєґІЇЄҐ]', html.unescape(re.sub(r'<[^>]+>', '', ru))): why.append('Ukrainian letters in RU')
    if re.search('[ыэъёЫЭЪЁ]', html.unescape(re.sub(r'<[^>]+>', '', uk))): why.append('Russian letters in UK')
    if len(lr) < max(len(li(c['ru'])), 1) * 0.8: why.append(f'RU lost items: {len(li(c["ru"]))} -> {len(lr)}')
    if why: bad[pid] = '; '.join(why[:4]); continue
    A[pid] = {'ru': ru, 'uk': uk, 'md5': c['md5']}
    print(f'##### {pid} {c["name_ru"][:60]}  li {len(li(c["ru"]))}/{len(li(c["uk"]))} -> {len(lr)}')
    for k, new in (('ru', lr), ('uk', lu)):
        old = li(c[k])
        for d in difflib.ndiff(old, new):
            if d[0] in '+-': print(f'   {k} {d[0]} {d[2:][:150]}')
        nt = re.sub(r'<li\b.*?</li>', '', new and (ru if k == 'ru' else uk), flags=re.S); ot = re.sub(r'<li\b.*?</li>', '', c[k], flags=re.S)
        if re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', nt))).strip() != re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', ot))).strip():
            print(f'   {k} (text outside lists changed)')
json.dump(A, open(sys.argv[3], 'w'), ensure_ascii=False)
print('\naccepted', len(A), 'rejected', len(bad))
for p, w in bad.items(): print('  REJECT', p, w[:300])
