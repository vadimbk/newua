#!/usr/bin/env python3
"""Build the before/after list of the Ukrainian storefront strings. Read-only for the site.
usage: build.py raw.json   (raw.json = {file#key: current value}, dumped from the language files)"""
import json, re, sys, glob
raw = json.load(open(sys.argv[1]))
norm = lambda s: re.sub(r'\s+', ' ', s).strip()
apos = lambda s: s.replace('&#39;', "'")
rules, sec, bad = {}, None, []
for f in sorted(glob.glob('rules_*.txt')):
    for l in open(f):
        l = l.rstrip('\n')
        if l.startswith('@'): sec = l[1]; continue
        if '\t' not in l: continue
        k, new = l.split('\t', 1)
        if k not in raw: bad.append(('NOKEY', k)); continue
        if k in rules: bad.append(('DUP', k))
        if new.startswith('~'):
            v = raw[k] if '&#39;' in new else apos(raw[k])
            for p in new[1:].split(';;'):
                a, b = p.split('=>', 1)
                rx = re.compile(r'\s+'.join(re.escape(x) for x in a.split(' ')))
                if not rx.search(v): bad.append(('NOFRAG', k, a)); continue
                v = rx.sub(lambda m: b, v)
            new = v
        rules[k] = (sec, new)
# the same old string under another key gets the same new one
by_old = {}
for k, r in rules.items(): by_old.setdefault(norm(raw[k]), set()).add(r)
# never used on this shop (0 rows in the DB) or not installed
SKIP = re.compile(r'^(affiliate/|mail/affiliate|mail/voucher|account/(affiliate|voucher|recurring|tracking)|extension/recurring|extension/total/(voucher|credit)|extension/module/affiliate|extension/payment/(liqpaypro|liqpayplus_(card|cash|invoice|moment|privat|qrcode)|moneybookers|free_checkout)|extension/shipping/(flat|item|weight|justin|novaposhtacopy))')
for k, v in raw.items():
    if k in rules or SKIP.match(k): continue
    c = by_old.get(norm(v)) if 'heading_title' not in k and 'text_checkout_' not in k else None
    if c and len({n for _, n in c}) == 1: rules[k] = next(iter(c))
PAT = [(r'(^|[>.!?]\s*)будь Ласка', r'\1Будь ласка'), (r'будь[- ][Лл]аска', 'будь ласка'),
 (r'має бути від (\d+) до (\d+) (символів|цифр)', r'має містити від \1 до \2 \3'), (r'має бути між (\d+) і (\d+) символами', r'має містити від \1 до \2 символів'),
 (r'\bневірно\b', 'неправильно'), (r'\bНевірний\b', 'Неправильний'), (r'\bнекоректно\b', 'неправильно'),
 (r'\(по спадаючій\)', '(за спаданням)'), (r'За кількіст ', 'За кількістю '), (r'\bПідтвердіть\b', 'Підтвердьте'),
 (r'Особистий Кабінет', 'Особистий кабінет'), (r'№ Замовлення', '№ замовлення'), (r'\bHTML розмітка', 'HTML-розмітка'),
 (r'^пароль\b', 'Пароль'), (r'^код\b', 'Код')]
for k, v in raw.items():
    if k in rules or SKIP.match(k): continue
    n = v
    for a, b in PAT: n = re.sub(a, b, n)
    if n != v: rules[k] = ('B', n)
for k in [k for k, r in rules.items() if norm(apos(r[1])) == norm(apos(raw[k]))]: del rules[k]
# placeholders and links must survive
ph = lambda s: sorted(x.lower() for x in re.findall(r'%\d*\$?[sdS]|\{\w+\}', s))
tags = lambda s: sorted(re.findall(r'<[^>]+>', apos(s)))
TYPO = '[\u00ab\u00bb\u201c\u201d\u2014\u2013]'
for k, (s, n) in rules.items():
    if ph(raw[k]) != ph(n): bad.append(('PH', k, ph(raw[k]), ph(n)))
    if tags(raw[k]) != tags(n): bad.append(('TAGS', k))
    if re.search('[ыэёъЫЭЁЪ]', n) or (re.search(TYPO, n) and not re.search(TYPO, raw[k])): bad.append(('CHARS', k, n[:80]))
json.dump({k: {'sec': s, 'old': raw[k], 'new': n} for k, (s, n) in rules.items()}, open('ui_changes.json', 'w'), ensure_ascii=False, indent=1)
left = [k for k, v in raw.items() if k not in rules and not SKIP.match(k) and re.search('[ыэёъЫЭЁЪ]', v)]
print('changes', len(rules), 'unique', len({(norm(raw[k]), n) for k, (s, n) in rules.items()}), 'bad', len(bad), 'russian left', left)
for b in bad: print(b)
