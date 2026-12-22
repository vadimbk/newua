#!/usr/bin/env python3
"""check.py <work dir>: checks of content.json by script, no LLM. Prints and writes <dir>/check.tsv: pid, kind, detail.
 maker   - a number of a fnirsi.com spec row (or of the fnirsi.cn 产品参数 block) found nowhere on the new card
 old     - a number of our old card (text or attribute) found nowhere on the new card (attributes, kept old rows, text)
 spec    - a number in the text that is an attribute value (a spec left in the text)
 lang    - Russian letters in UK, Ukrainian letters in RU
 word    - forbidden words and characters
 pair    - RU and UK name of one row disagree on the unit"""
import html, json, re, sys

W = sys.argv[1]
C = json.load(open(W + '/content.json')); D = json.load(open(W + '/dump_ls_first.json')); B = json.load(open(W + '/bundles.json'))
P = {p['handle']: p for p in json.load(open(W + '/com/products.json'))['products']}
CN = json.load(open(W + '/cn_pages.json'))
plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(s or ''))))


def nums(s):
    s = plain(s).replace(',', '.')
    s = re.sub(r'(?<=\d) (?=\d{3}\b)', '', s)
    o = set()
    for n in re.findall(r'\d+(?:\.\d+)?', s):
        n = n.rstrip('0').rstrip('.') if '.' in n else n.lstrip('0') or '0'
        o.add(n)
    return o


TRIVIAL = {'0', '1', '2', '3', '4', '5', '10', '100'}
out = []
for pid, c in C.items():
    b = B[pid]; card = ' '.join(a[2] + ' ' + a[0] for a in c['attrs']) + ' ' + c['desc']['2']
    kept = [(n, t) for aid, l, n, t in D[pid]['attrs'] if l == '2']
    dropped = {d[0] for d in c['del']}
    card_all = card + ' ' + ' '.join(t for n, t in kept if n not in dropped) + ' ' + plain(D[pid]['name']['2'])
    have = nums(card_all)
    if b['handle']:
        body = P[b['handle']]['body_html'] or ''
        rows = re.findall(r'(?s)<div class="spec-title">(.*?)</div>\s*<div class="spec-desc">(.*?)</div>', body)
        for t, v in rows:
            if re.search(r'(?i)brand|model|weight.*package|package', t): continue
            m = nums(v) - have - TRIVIAL
            if m: out.append((pid, 'maker', '%s: %s  (missing %s)' % (plain(t), plain(v), ' '.join(sorted(m)))))
    old = plain(D[pid]['desc']['2']) + ' ' + ' '.join(t for n, t in kept)
    m = nums(old) - have - TRIVIAL
    if m: out.append((pid, 'old', ' '.join(sorted(m, key=lambda x: float(x)))))
    an = nums(' '.join(a[2] for a in c['attrs'])) - TRIVIAL
    for l in ('2', '3'):
        tx = plain(re.sub(r'(?s)<h2>(Комплектация|Комплектація)</h2>.*', '', c['desc'][l]))
        tx = re.sub(r'FNIRSI[\w\- ]{0,20}|\b[A-Z]{1,5}-?\d[\w\-+]*', ' ', tx)
        sp = nums(tx) & an
        if sp: out.append((pid, 'spec', l + ': ' + ' '.join(sorted(sp))))
        if l == '3' and re.search(r'[ыэъё]', plain(c['desc'][l]) + ' '.join(a[1] + a[3] for a in c['attrs'])): out.append((pid, 'lang', 'UK has ы/э/ъ/ё'))
        if l == '2' and re.search(r'[іїєґ]', plain(c['desc'][l]) + ' '.join(a[0] + a[2] for a in c['attrs'])): out.append((pid, 'lang', 'RU has і/ї/є/ґ'))
        w = re.findall(r'(?i)уникальн\w*|лучш\w*|идеальн\w*|ідеальн\w*|найкращ\w*|повинн\w*|наявн\w*|гаранти\w*|&lt;|&gt;|&amp;|[<>&](?![a-z/!])', html.unescape(re.sub(r'</?(p|h2|ul|li|strong)>', '', c['desc'][l])))
        if w: out.append((pid, 'word', l + ': ' + ' '.join(sorted(set(w)))))
    for a in c['attrs']:
        u1 = re.search(r',\s*([^,]+)$', a[0]); u2 = re.search(r',\s*([^,]+)$', a[1])
        if bool(u1) != bool(u2): out.append((pid, 'pair', '%s / %s' % (a[0], a[1])))
open(W + '/check.tsv', 'w').write('\n'.join('\t'.join(x) for x in out) + '\n')
import collections
print(dict(collections.Counter(x[1] for x in out)))
