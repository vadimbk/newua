#!/usr/bin/env python3
"""Build data/desc_words/plan_<ls|prod>.json for numbers written in words by a machine translation (num_words.py). A number is written only when the text of the
other language of the same card holds the same digits. Usage: num_plan.py <ls|prod> <dump.jsonl of desc_dump.php>"""
import json, re, sys, os, html, collections
import num_words as n
H = os.path.dirname(os.path.abspath(__file__)); F = ('name', 'meta_title', 'meta_description', 'description', 'tag')
ONE = {'869321', '871651', '879239', '888326', '888327', '892168', '892174', '897224', '897659', '901892', '901894', '7799793'}   # cards where a single "thousand" stands for 1000
SURE = {('7803332', 1832), ('7803333', 1832)}   # 1000 C = 1832 F, the Russian text has no such line
KEEP = {'902762'}                               # "two thousand pictures" is right
plain = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', ' ', html.unescape(html.unescape(s or ''))))
UNIT = r'(?:°|℃|℉|\)|&(?:amp;)*deg;)'
def fix(t, p, other, log):
    def f(m):
        s = m.group(0); v = n.value(s); many = len(re.split(r'[ \u00a0-]+', s)) > 1; a, b = t[:m.start()], t[m.end():]
        if v is None or p in KEEP or not many and not (p in ONE and v == 1000 and 'тисяч' in s.lower()): return s
        if not re.search(r'(?<!\d)%d(?!\d)' % v, other) and (p, v) not in SURE: log.append((p, v, s)); return s
        r = re.search(r'(?:°|℃|℉|&(?:amp;)*deg;)\s*[FCС]?\s*$|\(-\d+\s*$', a) and re.match(r'\s*' + UNIT, b)   # the sign ~ of a range was lost too
        return ('~ ' if r else '') + str(v)
    t = n.RUN.sub(f, t)
    t = re.sub(r'\bDT - (?=1531\b)', 'DT-', t)
    def g(m):   # "+1221" instead of "1221", "+1832" instead of "~ 1832"
        if re.search(r'\+\s?%s(?!\d)' % m.group(2), other) or not re.search(r'(?<!\d)%s(?!\d)' % m.group(2), other): return m.group(0)
        return m.group(1) + ('~ ' if re.search(r'~\s?%s(?!\d)' % m.group(2), other) else '') + m.group(2)
    return re.sub(r'(^|[\s(;,-])\+(1\d{3})(?!\d)', g, t) if '+1' in t else t
CODE = re.compile(r'(?i)(?<![A-Za-z°º⁰])([A-Z]{1,5})-\+(\d{3,6})(?!\d)')
def codes(t, p, card, log):
    """YT-+1854 -> YT-1854 when the card holds the same code without the plus, or its digits in the article"""
    def f(m):
        if re.search(r'(?i)(?<![A-Za-z])%s[- ]?%s(?!\d)' % m.groups(), card): return m.group(1) + '-' + m.group(2)
        log.append((p, m.group(0))); return m.group(0)
    return CODE.sub(f, t)
if __name__ == '__main__':
    site, dump = sys.argv[1:3]; C = collections.defaultdict(dict); P = []; log = []
    for line in open(dump, encoding='utf8'):
        j = json.loads(line); C[j['product_id']][j['language_id']] = j
    for p, c in C.items():
        for l, k in (('2', '3'), ('3', '2')):
            if l not in c: continue
            other = None
            for f in F:
                o = c[l].get(f) or ''
                if not n.RUN.search(o) and '-+' not in o and not (l == '3' and '+1' in o): continue
                if other is None: other = ' '.join(plain(c.get(k, {}).get(x)) for x in F)
                t = fix(o, p, other, log)
                if CODE.search(t): t = codes(t, p, ' '.join(plain(y.get(x)) for y in c.values() for x in F + ('upc',)), log)
                if t != o: P.append([int(p), f, o, t, int(l)])
    os.makedirs(H + '/data/desc_words', exist_ok=True); json.dump(P, open(f'{H}/data/desc_words/plan_{site}.json', 'w'), ensure_ascii=False)
    print(site, 'plan', len(P), dict(collections.Counter((x[4], x[1]) for x in P)), 'cards', len({x[0] for x in P}), 'not confirmed', log[:10])
