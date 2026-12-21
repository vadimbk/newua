#!/usr/bin/env python3
"""stock_word_plan.py <dump.json> <plan.json>: dump = rows of category, OCFilter and FAQ texts; the plan holds only the changed fields.
UK texts: pairs from stock_word_pairs.tsv; both languages: delivery 1-3 days -> 3-5 days."""
import json, re, sys, html
D = json.load(open(sys.argv[1])); used = set(); plan = []; left = []
AP = "(?:'|\u2019|&#0?39;|&rsquo;|&amp;#0?39;)"; DS = '(?:-|\u2013|\u2014|&ndash;|&mdash;)'; SP = r'(?:\s|\u00a0|&nbsp;)+'
def rx(a):
    o = ''
    for ch in re.split(r"( |'|-)", a): o += {' ': SP, "'": AP, '-': DS}.get(ch, re.escape(ch))
    return re.compile(o)
R = [(a, rx(a), b) for a, b in (l.rstrip('\n').split('\t') for l in open('stock_word_pairs.tsv') if '\t' in l)]
T = re.compile(r'(?<![\d.,-])1(\s?' + DS + r'\s?)3(' + SP + r')(дні|днів|дня|дней)(?!\w)'); days = [0]
def term(m): days[0] += 1; return '3' + m[1] + '5' + m[2] + ('дней' if m[3] in ('дня', 'дней') else 'днів')
for t, pk, i, l, k, v in D:
    n = v
    if str(l) == '3':
        for a, r, b in R:
            n, c = r.subn(lambda m: b, n)
            if c: used.add(a)
        if re.search('наявн', n, re.I): left.append((t, i, k, re.findall(r'.{0,60}[Нн]аявн.{0,40}', n)[:3]))
    if t in ('category_description', 'ocfilter_page_description', 'seo_faq_description'): n = T.sub(term, n)
    if n != v:
        if re.findall(r'<[^>]+>|&lt;.*?&gt;', v) != re.findall(r'<[^>]+>|&lt;.*?&gt;', n): print('TAGS', t, i, k)
        plan.append([t, pk, i, l, k, v, n])
json.dump(plan, open(sys.argv[2], 'w'), ensure_ascii=False)
print('fields', len(plan), 'delivery', days[0], 'pairs not used', [a for a, _, _ in R if a not in used], 'left', len(left)); [print('  ', x) for x in left]
