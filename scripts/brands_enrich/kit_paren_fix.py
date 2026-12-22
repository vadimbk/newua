#!/usr/bin/env python3
"""kit_paren_fix.py <out dir>: kit lists of EMT cards cut inside parentheses (dump_before.json) -> <out>/content.json (desc only).
Items split at the commas of "(I, B, K)" are joined again; a UK item cut short is rebuilt from the RU item of the same position
(bit codes are the same in both languages)."""
import json, re, html, sys, os
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
D = json.load(open(B + 'dump_before.json'))
out_dir = sys.argv[1]; os.makedirs(out_dir, exist_ok=True)

def items(ul):
    return re.findall(r'<li>(.*?)</li>', ul, re.S)

def join(lis):
    res, buf = [], None
    for l in lis:
        if buf is not None:
            buf += ', ' + l
            if buf.count('(') == buf.count(')'):
                res.append(buf); buf = None
        elif l.count('(') > l.count(')'):
            buf = l
        else:
            res.append(l)
    if buf is not None:
        res.append(buf)
    return res

C = {}
for pid, c in D.items():
    t = {lg: html.unescape(c['desc'].get(lg, '')) for lg in '23'}
    if not any(l.count('(') != l.count(')') for lg in '23' for ul in re.findall(r'<ul>(.*?)</ul>', t[lg], re.S) for l in items(ul)):
        continue
    new = {}
    for lg in '23':
        def rep(m):
            return '<ul>' + ''.join('<li>%s</li>' % l for l in join(items(m.group(1)))) + '</ul>'
        new[lg] = re.sub(r'<ul>(.*?)</ul>', rep, t[lg], flags=re.S)
    ru = [items(u) for u in re.findall(r'<ul>(.*?)</ul>', new['2'], re.S)]
    uk = [items(u) for u in re.findall(r'<ul>(.*?)</ul>', new['3'], re.S)]
    for ui, (r, u) in enumerate(zip(ru, uk)):
        for i, (rl, ul_) in enumerate(zip(r, u)):
            if ul_.count('(') > ul_.count(')') and rl.count('(') == rl.count(')'):
                fixed = ul_.split('(', 1)[0] + '(' + rl.split('(', 1)[1].replace('круглая', 'кругла')
                new['3'] = new['3'].replace('<li>%s</li>' % ul_, '<li>%s</li>' % fixed, 1)
    bad = [l for lg in '23' for u in re.findall(r'<ul>(.*?)</ul>', new[lg], re.S) for l in items(u) if l.count('(') != l.count(')')]
    print(pid, 'LEFT' if bad else 'ok', bad[:2])
    C[pid] = {'desc': new, 'attrs': [], 'del_ids': [], 'main': '', 'extra': []}
json.dump(C, open(out_dir + '/content.json', 'w'), ensure_ascii=False, indent=1)
print(len(C), 'cards')
