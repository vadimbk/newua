#!/usr/bin/env python3
"""long_text.py jobs <out prefix> <parts> <work dir> ..   - cards that keep their long text: specs and kits still only in the text -> job files for rules_old.txt
   long_text.py check <work dir> ..                      - what clean() removes, by class
clean(ru html, uk html) -> [ru, uk] html without spec lines, kit lists and headings left empty; prose and features stay. Used by content.py"""
import collections, html, json, re, sys
C1 = r'(?:\u043e\u0441\u043d\u043e\u0432\u043d\w+ |\u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\w+ |\u0442\u0435\u0445\u043d\u0456\u0447\u043d\w+ |\u043e\u0431\u0449\w+ |\u0437\u0430\u0433\u0430\u043b\u044c\u043d\w+ |\u043e\u0441\u043d\u043e\u0432\u043d\u0456 )*'
SPEC = re.compile('(?i)^\\W*' + C1 + '(?:\u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\\w*|\u043f\u0430\u0440\u0430\u043c\u0435\u0442\\w*|\u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\\w*|\u0441\u043f\u0435\u0446\u0438\u0444\u0456\u043a\u0430\u0446\\w*|\u0440\u0430\u0437\u043c\u0435\u0440\u044b|\u0440\u043e\u0437\u043c\u0456\u0440\u0438)[^.]{0,60}:?\\W*$')
KIT = re.compile('(?i)^\\W*(?:\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u0430\u0446\\w*|\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442(?: \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438| \u043f\u043e\u0441\u0442\u0430\u0447\u0430\u043d\u043d\u044f)?|[\u0432\u0443] \u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\\w*[^:.]{0,40}|\u043d\u0430\u0431\u043e\u0440 \u0441\u043e\u0434\u0435\u0440\u0436\u0438\u0442|\u043d\u0430\u0431\u0456\u0440 \u043c\u0456\u0441\u0442\u0438\u0442\u044c|(?:\u0432 )?\u0441\u043e\u0441\u0442\u0430\u0432\\w* \u043d\u0430\u0431\u043e\u0440\u0430|\u0441\u043a\u043b\u0430\u0434 \u043d\u0430\u0431\u043e\u0440\u0443|\u0432 \u043d\u0430\u0431\u043e\u0440 \u0432\u0445\u043e\u0434\u044f\u0442|\u0434\u043e \u043d\u0430\u0431\u043e\u0440\u0443 \u0432\u0445\u043e\u0434\u044f\u0442\u044c|\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442 \u0441\u043e\u0434\u0435\u0440\u0436\u0438\u0442|\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442 \u043c\u0456\u0441\u0442\u0438\u0442\u044c)\\s*:?\\W*$')
KITL = re.compile('(?i)^\\W*(?:[\u0432\u0443] \u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\\w*|\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u0430\u0446\\w*|\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442)\\s*[:-]\\s*\\S')
HEAD = re.compile(r'^[^.!?]{3,70}:$')
LINE = re.compile(r'^\W*([^:=]{2,48}?)\s*[:=]\s*(\S.{0,110})$')
BARE = re.compile('(?i)^(?:(?:\u043c\u0430\u043a\u0441|\u043c\u0438\u043d|\u043c\u0456\u043d|\u043d\u043e\u043c\u0438\u043d\u0430\u043b\u044c\u043d|\u043d\u043e\u043c\u0456\u043d\u0430\u043b\u044c\u043d|\u0440\u0430\u0431\u043e\u0447|\u0440\u043e\u0431\u043e\u0447|\u043e\u0431\u0449|\u0437\u0430\u0433\u0430\u043b\u044c\u043d|\u0432\u043d\u0443\u0442\u0440\u0435\u043d\u043d|\u0432\u043d\u0443\u0442\u0440\u0456\u0448\u043d|\u043d\u0430\u0440\u0443\u0436\u043d|\u0437\u043e\u0432\u043d\u0456\u0448\u043d|\u0440\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u0443\u0435\u043c|\u0440\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u043e\u0432\u0430\u043d)\\w*\\.? )*(?:\u0432\u0435\u0441|\u0432\u0430\u0433\u0430|\u043c\u0430\u0441\u0441\u0430|\u043c\u0430\u0441\u0430|\u0434\u043b\u0438\u043d\u0430|\u0434\u043e\u0432\u0436\u0438\u043d\u0430|\u0448\u0438\u0440\u0438\u043d\u0430|\u0432\u044b\u0441\u043e\u0442\u0430|\u0432\u0438\u0441\u043e\u0442\u0430|\u0433\u043b\u0443\u0431\u0438\u043d\u0430|\u0433\u043b\u0438\u0431\u0438\u043d\u0430|\u0442\u043e\u043b\u0449\u0438\u043d\u0430|\u0442\u043e\u0432\u0449\u0438\u043d\u0430|\u0434\u0438\u0430\u043c\u0435\u0442\u0440|\u0434\u0456\u0430\u043c\u0435\u0442\u0440|\u043c\u043e\u0449\u043d\u043e\u0441\u0442\u044c|\u043f\u043e\u0442\u0443\u0436\u043d\u0456\u0441\u0442\u044c|\u043d\u0430\u043f\u0440\u044f\u0436\u0435\u043d\u0438\u0435|\u043d\u0430\u043f\u0440\u0443\u0433\u0430|\u0440\u0430\u0437\u043c\u0435\u0440\w*|\u0440\u043e\u0437\u043c\u0456\u0440\w*|\u0433\u0430\u0431\u0430\u0440\u0438\u0442\w*|\u0435\u043c\u043a\u043e\u0441\u0442\u044c|\u0454\u043c\u043d\u0456\u0441\u0442\u044c|\u043c\u0456\u0441\u0442\u043a\u0456\u0441\u0442\u044c|\u043e\u0431\u044a\u0435\u043c|\u043e\u0431.\u0454\u043c|\u0447\u0430\u0441\u0442\u043e\u0442\u0430|\u0434\u0430\u0432\u043b\u0435\u043d\u0438\u0435|\u0442\u0438\u0441\u043a|\u0441\u043a\u043e\u0440\u043e\u0441\u0442\u044c|\u0448\u0432\u0438\u0434\u043a\u0456\u0441\u0442\u044c|\u043e\u0431\u043e\u0440\u043e\u0442\u044b|\u043e\u0431\u0435\u0440\u0442\u0438|\u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b|\u043c\u0430\u0442\u0435\u0440\u0456\u0430\u043b|\u043f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c|\u0432\u0438\u0440\u043e\u0431\u043d\u0438\u043a|\u0441\u0442\u0440\u0430\u043d\u0430|\u043a\u0440\u0430\u0457\u043d\u0430|\u0433\u0430\u0440\u0430\u043d\u0442\u0438\u044f|\u0433\u0430\u0440\u0430\u043d\u0442\u0456\u044f|\u0442\u0438\u043f|\u0432\u0438\u0434|\u043a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e|\u043a\u0456\u043b\u044c\u043a\u0456\u0441\u0442\u044c|\u0434\u0438\u0430\u043f\u0430\u0437\u043e\u043d|\u0434\u0456\u0430\u043f\u0430\u0437\u043e\u043d|\u0442\u0435\u043c\u043f\u0435\u0440\u0430\u0442\u0443\u0440\u0430|\u043a\u0432\u0430\u0434\u0440\u0430\u0442|\u043a\u043b\u0430\u0441\u0441|\u043a\u043b\u0430\u0441|\u0443\u0440\u043e\u0432\u0435\u043d\u044c|\u0440\u0456\u0432\u0435\u043d\u044c|\u0441\u0442\u0435\u043f\u0435\u043d\u044c|\u0441\u0442\u0443\u043f\u0456\u043d\u044c|\u0440\u0430\u0441\u0445\u043e\u0434|\u0432\u0438\u0442\u0440\u0430\u0442\u0430|\u043f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c\u043d\u043e\u0441\u0442\u044c|\u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0438\u0432\u043d\u0456\u0441\u0442\u044c|\u043c\u043e\u043c\u0435\u043d\u0442|\u043a\u0440\u0443\u0442\u044f\u0449\u0438\u0439|\u043a\u0440\u0443\u0442\u043d\u0438\u0439|\u0442\u043e\u0447\u043d\u043e\u0441\u0442\u044c|\u0442\u043e\u0447\u043d\u0456\u0441\u0442\u044c|\u043f\u0438\u0442\u0430\u043d\u0438\u0435|\u0436\u0438\u0432\u043b\u0435\u043d\u043d\u044f|\u0446\u0432\u0435\u0442|\u043a\u043e\u043b\u0456\u0440|\u0441\u043e\u0441\u0442\u0430\u0432|\u0441\u043a\u043b\u0430\u0434|\u043f\u043b\u043e\u0442\u043d\u043e\u0441\u0442\u044c|\u0449\u0456\u043b\u044c\u043d\u0456\u0441\u0442\u044c|\u043c\u043e\u0434\u0435\u043b\u044c|\u0431\u0440\u0435\u043d\u0434|\u0444\u043e\u0440\u043c\u0430|\u043d\u0430\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435|\u043f\u0440\u0438\u0437\u043d\u0430\u0447\u0435\u043d\u043d\u044f)(?![\\w])')  # a spec line without a colon
VERB = re.compile('(?i)\u043e\u0431\u0435\u0441\u043f\u0435\u0447\u0438\u0432\u0430|\u0437\u0430\u0431\u0435\u0437\u043f\u0435\u0447|\u043f\u043e\u0437\u0432\u043e\u043b\u044f|\u0434\u043e\u0437\u0432\u043e\u043b\u044f|\u0434\u0430\u0435\u0442|\u0434\u0430\u0454|\u0433\u0430\u0440\u0430\u043d\u0442\u0438\u0440\u0443|\u0433\u0430\u0440\u0430\u043d\u0442\u0443|\u043f\u043e\u0434\u0445\u043e\u0434\u0438\u0442|\u043f\u0456\u0434\u0445\u043e\u0434\u0438\u0442\u044c|\u043f\u0440\u0435\u0434\u043d\u0430\u0437\u043d\u0430\u0447|\u043f\u0440\u0438\u0437\u043d\u0430\u0447\u0435\u043d\w* \u0434\u043b\u044f|\u0438\u0437\u0433\u043e\u0442\u043e\u0432\u043b\u0435\u043d|\u0432\u0438\u0433\u043e\u0442\u043e\u0432\u043b\u0435\u043d|\u043c\u043e\u0436\u043d\u043e|\u043c\u043e\u0436\u043d\u0430')
def plain(s): return re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub('<[^>]+>', ' ', s))).replace('\xa0', ' ')).strip()
def blocks(d):
    """[kind, plain text]: li, h, p"""
    d = html.unescape(d); out = []; d = re.sub(r'(?i)<br\s*/?>', '\n', d)
    for m in re.finditer(r'(?is)<(li|h[1-6])\b[^>]*>(.*?)(?=</\1>|<li\b|<h[1-6]\b|</ul>|$)(?:</\1>)?|((?:(?!<li\b|<h[1-6]\b).)+)', d):
        k = 'li' if (m.group(1) or '').lower() == 'li' else 'h' if m.group(1) else 'p'
        for t in (re.split(r'(?i)</?(?:p|div|ul|ol|tr|table)\b[^>]*>|\n(?=\s*[-\u2022\u00b7])|\n', m.group(3)) if k == 'p' else [m.group(2)]):
            t = plain(t)
            if re.search(r'\w', t): out.append(['li' if k == 'p' and re.match(r'[-\u2022\u00b7\u2013]\s', t) else k, re.sub(r'^[-\u2022\u00b7\u2013]\s*', '', t)])
    return out
def classify(B):
    """kind of every block: keep | spec | kit | head"""
    R = []; mode = ''
    for i, (k, t) in enumerate(B):
        nxt = B[i + 1][0] if i + 1 < len(B) else ''
        if SPEC.match(t): mode = 'spec'; R.append('spec'); continue
        if KIT.match(t): mode = 'kit'; R.append('kit'); continue
        if k == 'h' or HEAD.match(t) and nxt == 'li': mode = ''; R.append('head'); continue
        if KITL.match(t): R.append('kit'); continue
        m = LINE.match(t); val = m and len(t) < 160 and (re.search(r'\d', m.group(2)) or len(m.group(2)) < 60) and not re.search(r'[.!?]\s+\S', m.group(2))
        if mode == 'kit' and len(t) < 140 and (k == 'li' or not re.search(r'[.!?]$', t)): R.append('kit'); continue
        if val and (k == 'li' or mode == 'spec' or re.search(r'\d', m.group(2))): R.append('spec'); continue
        if len(t) < 110 and k != 'h' and BARE.match(t.replace('\u0451', '\u0435')) and not VERB.search(t) and not re.search(r'[.!?]\s+\S', t): R.append('spec' if mode == 'spec' else 'bare'); continue
        if mode == 'spec' and k == 'li' and re.search(r'\d', t) and len(t) < 90: R.append('spec'); continue
        if mode == 'kit' and k != 'li': mode = ''
        R.append('keep')
    return R
def covered(t, table):
    """all numbers of the line are in the attribute table (other units allowed), or its words are"""
    f = lambda z: [float(i.replace(',', '.')) for i in re.findall(r'\d+(?:[.,]\d+)?', z)]; h = f(table); n = f(t); w = re.sub(r'^\S+\s+', '', t.lower()).strip(' .;')
    return all(any(abs(x * m - i) <= .03 * max(i, .01) for i in h for m in (1, 10, .1, 1000, .001, 25.4, 100, .01)) for x in n) if n else w[:14] in table.lower()
def clean(ru, uk, table=''):
    """[ru html, uk html] without specs and kits; None = nothing to remove. The Russian classes rule when both texts have the same blocks"""
    pic = []; hide = lambda s: re.sub(r'(?i)<img\b[^>]*>', lambda m: pic.append(m.group(0)) or '<p>[[IMG%d]]</p>' % (len(pic) - 1), html.unescape(s or '')); a, b = blocks(hide(ru)), blocks(hide(uk)); x, y = classify(a), classify(b)
    x = [('spec' if covered(t, table) else 'keep') if c == 'bare' else c for (k, t), c in zip(a, x)]; y = [('spec' if covered(t, table) else 'keep') if c == 'bare' else c for (k, t), c in zip(b, y)]
    if len(a) == len(b): y = ['kit' if 'kit' in (i, j) else 'spec' if 'spec' in (i, j) else i for i, j in zip(x, y)]; x = y
    if not {'spec', 'kit'} & set(x + y): return None
    R = []
    for B, C in ((a, x), (b, y)):
        L = [(k, t, c) for (k, t), c in zip(B, C) if c not in ('spec', 'kit')]; L = [r for i, r in enumerate(L) if not (r[2] == 'head' and (i + 1 == len(L) or L[i + 1][2] == 'head'))]; o = ''; ul = 0
        for k, t, c in L:
            if (k == 'li') != ul: o += '</ul>\n' if ul else '<ul>\n'; ul = not ul
            o += '<li>%s</li>\n' % t if k == 'li' else '<h3>%s</h3>\n' % t.rstrip(':') if c == 'head' else '<p>%s</p>\n' % t
        R.append(re.sub(r'\[\[IMG(\d+)\]\]', lambda m: pic[int(m.group(1))], o + ('</ul>\n' if ul else '')).strip())
    return R
def load(W):
    T = {c for x in json.load(open('save/yato_20261221/txt/index.json')).values() for c in x['cards']}; A = json.load(open(W + '/before_ls_dump.json')); return A, {p for p in A if p not in T and A[p]['desc'].get('2')}
if __name__ == '__main__':
    if sys.argv[1] == 'check':
        n = collections.Counter(); D = []
        for W in sys.argv[2:]:
            A, K = load(W)
            for p in K:
                a, b = blocks(A[p]['desc']['2']), blocks(A[p]['desc'].get('3', '')); x, y = classify(a), classify(b); n['cards'] += 1; n['other number of blocks'] += len(a) != len(b); n['other classes'] += len(a) == len(b) and x != y; n.update('ru ' + i for i in x); n['with specs'] += 'spec' in x; n['with kit'] += 'kit' in x
                if len(a) != len(b) or x != y: D.append((p, len(a), len(b), [i for i in range(min(len(a), len(b))) if x[i] != y[i]][:4]))
        print(dict(n)); print(D[:20])
    else:
        O, N = sys.argv[2], int(sys.argv[3]); J = []
        for W in sys.argv[4:]:
            A, K = load(W); F = json.load(open(W + '/attrs_final.json')); num = lambda t: {x.replace(',', '.') for x in re.findall(r'\d+(?:[.,]\d+)?', t)}
            for p in sorted(K, key=int):
                B = blocks(A[p]['desc']['2']); R = classify(B); U = blocks(A[p]['desc'].get('3', '')); V = classify(U); at = F.get(p, []); now = '; '.join(a[0] + ': ' + a[2] for a in at); hn = num(now + ' ' + A[p]['name']['2']); kit = any(a[0].startswith('\u041a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u0430\u0446') for a in at)
                L = [t for (k, t), r in zip(B, R) if r == 'spec' and not SPEC.match(t) and (num(t) - hn or not num(t) and plain(LINE.match(t).group(2) if LINE.match(t) else t).lower()[:12] not in now.lower()) or r == 'kit' and not kit and not KIT.match(t)]
                if L: J.append('### %s\nNAME: %s\nOLD RU: %s\nOLD UK: %s\nNOW: %s\nLOOK: %s\n' % (p, plain(A[p]['name']['2']), ' / '.join(t for (k, t), r in zip(B, R) if r in ('spec', 'kit')), ' / '.join(t for (k, t), r in zip(U, V) if r in ('spec', 'kit')), now, ' / '.join(L)))
        k = -(-len(J) // N); print(len(J), 'cards'); [open('%s%d.txt' % (O, i + 1), 'w').write('\n'.join(J[i * k:i * k + k])) for i in range(N)]
