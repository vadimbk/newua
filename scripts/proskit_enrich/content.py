#!/usr/bin/env python3
"""content.py <work dir>: final_attrs.json + photos_final.json + texts (txt/tr_raw_*.txt, texts_hand.json, or the old text without specs and kit) -> content.json
for proskit_enrich.php; report.txt = removed lines and defects. A long old text keeps its prose and features, clean markup."""
import collections, glob, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from textspec import SUB, low, nums, tsv; from blocks import dec
W = sys.argv[1]; T = json.load(open(W + '/textspec.json')); A = json.load(open(W + '/cards_ls_0.json')); F = json.load(open(W + '/final_attrs.json')); PH = json.load(open(W + '/photos_final.json'))
NEW = {}; rep = []; st = collections.Counter(); PROPS = {c[0] for c in tsv('props.tsv')}
for f in sorted(glob.glob(W + '/txt/tr_raw_*.txt')):
    for l in open(f, encoding='utf-8'):
        c = l.rstrip('\n').split('\t')
        if len(c) == 5: NEW[c[0]] = c[1:]
        elif l.strip(): rep.append('BAD LINE %s %s' % (f, l[:60]))
NEW.update(json.load(open(H + '/texts_hand.json')))
FIX = [c for c in tsv('text_fix.tsv')] if os.path.exists(H + '/text_fix.tsv') else []  # pid (or *), lang (ru, uk), old, new: corrections by hand
hit = lambda a, q: a == q[:-1] if q.endswith('$') else a.startswith(q)
DROP = {(c[0], c[1]) for c in tsv('drop_lines.tsv')} if os.path.exists(H + '/drop_lines.tsv') else set()  # pid, beginning of the RU line
esc = lambda s: s.replace('<', '&lt;').replace('>', '&gt;')
def sub(s, l):
    for a, b in SUB[l]: s = a.sub(b, s)
    return re.sub(r'\s+([,;.:])(?=\s|$)', r'\1', re.sub(r'\s+', ' ', re.sub(r'<!--.*?-->', '', s))).replace('\u0451', '\u0435' if l == 'ru' else '\u0451').strip()
RGX = [(c[0], re.compile(c[1]), c[2] if len(c) > 2 else '') for c in tsv('text_regex.tsv')]
USED = set()
def fixes(p, l, s, hand=1):
    for q, a, b in RGX:
        if q == l: s = a.sub(b, s)
    for c in FIX if hand else []:
        if c[0] in (p, '*') and c[1] == l:
            if c[2] in s: USED.add(tuple(c))
            s = s.replace(c[2], c[3] if len(c) > 3 else '')
    return s
LINE = {}  # line_fix_*.tsv: n, corrected RU, corrected UK ('-' = as is); old_lines.tsv: n, RU, UK
if os.path.exists(W + '/txt/old_lines.tsv'):
    ol = {c[0]: c for c in (x.rstrip('\n').split('\t') for x in open(W + '/txt/old_lines.tsv', encoding='utf-8'))}
    for f in sorted(glob.glob(W + '/txt/line_fix_*.tsv')):
        for x in open(f, encoding='utf-8'):
            c = x.rstrip('\n').split('\t')
            if len(c) != 3 or c[0] not in ol: rep.append('BAD FIX %s %s' % (f, x[:60])); continue
            LINE[ol[c[0]][1], ol[c[0]][2]] = [ol[c[0]][i] if c[i] == '-' else c[i] for i in (1, 2)]
PAIRS = {}
FEAT = '\u041e\u0441\u043e\u0431\u0435\u043d\u043d\u043e\u0441\u0442\u0438', '\u041e\u0441\u043e\u0431\u043b\u0438\u0432\u043e\u0441\u0442\u0456'
SPECW = re.compile('^(?:\u0420\u0435\u0437\u043a\u0430|\u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b|\u0420\u0430\u0437\u043c\u0435\u0440|\u0412\u0435\u0441|\u0414\u043b\u0438\u043d\u0430|\u0414\u0438\u0430\u043f\u0430\u0437\u043e\u043d|\u0422\u043e\u043b\u0449\u0438\u043d\u0430|\u0422\u0432\u0435\u0440\u0434\u043e\u0441\u0442\u044c|\u0418\u0437\u0433\u043e\u0442\u043e\u0432\u043b\u0435\u043d \u0438\u0437 \u0441\u0442\u0430\u043b\u0438|\u0441\u043e\u0432\u043c\u0435\u0441\u0442)', re.I)
GEN = {'\u043e\u043f\u0438\u0441\u0430\u043d\u0438\u0435', '\u043e\u0431\u0437\u043e\u0440'}  # headings without own sense
def old(p):
    """prose and features of the old text, both languages, without specs, kit, headings left empty and lines that only repeat the table"""
    at = ' '.join(x[3] for x in F.get(p, [])) + ' ' + ' '.join(html.unescape(html.unescape(a[3])) for a in A[p]['attrs'] if a[1] == '2'); an = {float(x) for x in nums(at)}
    name = low(html.unescape(html.unescape(A[p]['name']['2']))); L = []; seen = set()
    for k, a, b in T[p]['rest']:
        if k in ('ctx', 'kit', 'h:kit') or k == 'video': continue
        if any(hit(a, q) for r, q in DROP if r == p): rep.append('- %s [moved] %s' % (p, a[:110])); continue
        if k.startswith('h'):
            t = re.sub(r"\s*(?:\u0438\u043d\u0441\u0442\u0440\u0443\u043c\u0435\u043d\u0442\u0430 )?(?:Pro'?s ?[Kk]it)?\s*[A-Z0-9]+-?[A-Z0-9.-]*\d[A-Z0-9-]*\s*:?$", '', a) if k != 'h:spec' else FEAT[0]; u = b
            if k == 'h:spec': L.append(['h', FEAT[0], FEAT[1]]); continue
            if low(a) in GEN or low(a) == name or name in low(a): continue
            L.append(['h', a.rstrip(' :'), b.rstrip(' :')]); continue
        la = low(a)
        if la in PROPS or la in seen or (p, '*') in DROP or any(hit(a, q) for r, q in DROP if r == p): rep.append('- %s %s' % (p, a[:110])); continue
        if k == 'li:spec' and int(p) >= 7792651: rep.append('- %s [spec] %s' % (p, a[:110])); continue
        n = nums(a); item = k.startswith('li') or k == 'row'
        if k == 'row': rep.append('- %s [row] %s' % (p, a[:110])); continue
        if item and n and len(a) < 75 and ' - \u0434\u043b\u044f ' not in a and {float(x) for x in n} <= an and (len(re.findall('[\u0410-\u044f]{4,}', a)) <= 3 or SPECW.match(a)): rep.append('- %s [in the table] %s' % (p, a[:110])); continue
        seen.add(la); L.append(['li' if item else 'p', a, b])
    # headings: only with something under them; the same heading twice is one
    out = []
    for i, x in enumerate(L):
        if x[0] == 'h':
            if i + 1 >= len(L) or L[i + 1][0] == 'h': continue
            if out and any(y[0] == 'h' and low(y[1]) == low(x[1]) for y in out) and out[-1][0] == 'li': continue
        out.append(x)
    r = []
    for l, i in (('ru', 1), ('uk', 2)):
        h = []; ul = 0
        for x in out:
            q = tuple(fixes(p, y, sub(x[j], y), 0) for y, j in (('ru', 1), ('uk', 2))); PAIRS.setdefault(q, p); t = esc(fixes(p, l, LINE.get(q, q)[i - 1]))
            if x[0] == 'li':
                if not ul: h.append('<ul>'); ul = 1
                t = re.sub(r'[;.,]$', '', t); h.append('<li>' + t[:1].upper() + t[1:] + '</li>'); continue
            if ul: h.append('</ul>'); ul = 0
            h.append('<h2>%s</h2>' % t if x[0] == 'h' else '<p>%s</p>' % t)
        if ul: h.append('</ul>')
        r.append('\n'.join(h))
    return r
def tail(p):
    """videos and the few useful pictures of the old text"""
    o = []; s = dec(A[p]['desc']['2']); o += [m for m in re.findall(r'<iframe\b[^>]*>\s*</iframe>', s)]
    for x in re.findall(r'<img\b[^>]*src="([^"]+)"', s):
        if re.search(r'SS-207-tips|SS-989B-nozzles|SD-9314_work', x): o.append('<img src="%s" alt="" />' % x)
    return ''.join('\n<p>%s</p>' % x for x in o)
C = {}
for p in A:
    if p in NEW:
        t = [fixes(p, 'ru' if i < 2 else 'uk', NEW[p][i].strip()) for i in range(4)]; d = ['<p>%s</p>\n<p>%s</p>' % (esc(t[0]), esc(t[1])), '<p>%s</p>\n<p>%s</p>' % (esc(t[2]), esc(t[3]))]; st['new texts'] += 1
    elif any(not b for k, a, b in T[p]['rest']): d = None; rep.append('NO TEXT %s %s' % (p, A[p]['name']['2']))
    else: d = old(p); st['old texts cleaned'] += 1
    c = dict(desc={}, attrs=[[x[1], x[2], x[3], x[4]] for x in F.get(p, [])], main='', extra=[]); c['del'] = []
    if d: c['desc'] = {'2': d[0] + tail(p), '3': d[1] + tail(p)}
    if p in PH: c['main'], c['extra'] = PH[p]['main'], PH[p]['extra']
    C[p] = c
    if d:
        for l, s in zip(('ru', 'uk'), d):
            x = re.sub('<[^>]+>', ' ', s); v = len(x)
            if v < 180: rep.append('SHORT %s %s %d' % (p, l, v))
            if re.search('[\u2013\u2014\u00ab\u00bb\u201c\u201d\u2019\u2026]', s): rep.append('TYPOGRAPHY %s %s' % (p, l))
            if l == 'ru' and re.search('[\u0456\u0457\u0454\u0491]', x): rep.append('UK LETTERS IN RU %s' % p)
            if l == 'uk' and re.search('[\u044b\u044d\u0451\u044a]', x): rep.append('RU LETTERS IN UK %s: %s' % (p, re.findall(r'\S*[\u044b\u044d\u0451\u044a]\S*', x)[:4]))
rep += ['FIX NOT USED %s %s' % (c[0], c[2]) for c in FIX if tuple(c) not in USED]
if 'lines' in sys.argv: open(W + '/txt/old_lines.tsv', 'w', encoding='utf-8').write(''.join('%d\t%s\t%s\n' % (i, *q) for i, q in enumerate(PAIRS, 1)))
sys.path.insert(0, H + '/../lib'); import kit_purpose; kit_purpose.finish(C, A)   # kit and purpose go to the text, never to the attributes (Vadym 2026-12-21)
json.dump(C, open(W + '/content.json', 'w'), ensure_ascii=False); open(W + '/report.txt', 'w').write('\n'.join(rep)); print(dict(st), len(C), collections.Counter(r.split()[0] for r in rep))
