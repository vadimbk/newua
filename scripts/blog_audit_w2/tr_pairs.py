"""Print RU->UK approved pairs (sentences and links) from old cur_2/cur_3 that survive verbatim in new_2. Usage: tr_pairs.py <dir>"""
import re, sys, html as H
d = sys.argv[1]
r2 = open(d + '/cur_2.html', encoding='utf-8').read().replace('\r', '')
r3 = open(d + '/cur_3.html', encoding='utf-8').read().replace('\r', '')
new = open(d + '/new_2.html', encoding='utf-8').read()
txt = lambda s: re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', s))).strip()
newp = txt(new)
blocks = lambda s: [txt(b) for b in re.findall(r'<(?:p|li|h2|h3)[^>]*>(.*?)</(?:p|li|h2|h3)>', s, re.S)]
b2, b3 = blocks(r2), blocks(r3)
print('blocks', len(b2), len(b3), file=sys.stderr)
split = lambda s: [x for x in re.split(r'(?<=[.!?])\s+', s) if x]
pairs = []
for a, b in zip(b2, b3):
    if not a or '<img' in a:
        continue
    if a in newp:
        pairs.append((a, b)); continue
    sa, sb = split(a), split(b)
    if len(sa) == len(sb):
        for x, y in zip(sa, sb):
            if len(x) > 25 and x in newp:
                pairs.append((x, y))
    else:
        print('MISMATCH', len(sa), len(sb), a[:60], file=sys.stderr)
for x, y in pairs:
    print('  "%s" -> "%s"' % (x, y))
l2 = re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', r2)
l3 = re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', r3)
print('LINKS', len(l2), len(l3), file=sys.stderr)
for (a, t), (b, u) in zip(l2, l3):
    print('  <a href="%s">%s</a> -> <a href="%s">%s</a>' % (a, txt(t), b, txt(u)))
for i in re.findall(r'alt="([^"]*)"', r2):
    print('ALT', i)
