"""Compare RU and UK HTML structure: tag sequence, styles, link hrefs, numbers, typography. Usage: struct_cmp.py ru.html uk.html"""
import re, sys, html as H
ru, uk = (open(p, encoding='utf-8').read() for p in sys.argv[1:3])
tags = lambda s: re.findall(r'<(/?\w+)', s)
print('tags equal:', tags(ru) == tags(uk), len(tags(ru)), len(tags(uk)))
st = lambda s: re.findall(r'style="[^"]*"', s)
print('styles equal:', st(ru) == st(uk))
hr = lambda s: re.findall(r'href="([^"]+)"', s)
print('hrefs ru:', hr(ru)); print('hrefs uk:', hr(uk))
src = lambda s: re.findall(r'src="([^"]+)"', s)
print('img src equal:', src(ru) == src(uk))
txt = lambda s: H.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r' style="[^"]*"', '', s)))
num = lambda s: re.findall(r'\d+(?:[.,]\d+)*', txt(s))
nr, nu = num(ru), num(uk)
print('numbers equal:', nr == nu)
if nr != nu:
    import difflib
    for op in difflib.SequenceMatcher(None, nr, nu).get_opcodes():
        if op[0] != 'equal': print('  ', op[0], nr[op[1]:op[2]], nu[op[3]:op[4]])
bad = [chr(c) for c in (171, 187, 8212, 8211, 8216, 8217, 8220, 8221, 8230, 700)]
print('typography in uk:', {b: uk.count(b) for b in bad if b in uk})
print('cyrillic ru letters in uk (ы э ъ ё):', re.findall(r'\w*[ыэъё]\w*', txt(uk))[:20])
print('h2 uk:', re.findall(r'<h2>(.*?)</h2>', uk))
