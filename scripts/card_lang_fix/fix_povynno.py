#!/usr/bin/env python3
"""Owner 2026-12-20: Ukrainian has no "повинно": "має бути" / "мусить бути" by context. Replaces повинен/повинно/повинна/повинне/повинні in the Ukrainian
language files of the shop and the admin (html/*/language/uk-ua, their OCMOD cache copies, the UniXML module strings). A demand on the user is
"мусите / мусить" (owner: "Ви мусите прочитати і погодитися"), the rest "має / мають".
Prints every changed line. Usage: fix_povynno.py <site root> [--apply]"""
import re, sys, os, glob
root = sys.argv[1].rstrip('/'); apply = '--apply' in sys.argv
F = sorted(set(glob.glob(root + '/html/catalog/language/uk-ua/**/*.php', recursive=True) + glob.glob(root + '/html/admin/language/uk-ua/**/*.php', recursive=True)
               + glob.glob(root + '/storage/modification/**/language/uk-ua/**/*.php', recursive=True) + [root + '/html/system/library/unixml_lang.php']))
R = [(r'(?<![\w])([Вв]и) повинні(?![\w])', r'\1 мусите'), (r'канали повинні мати', 'канали мусять мати'), (r'Клієнт повинен виконати', 'Клієнт мусить виконати'),
     (r'(?<![\w])Повинен(?![\w])', 'Має'), (r'(?<![\w])повинен(?![\w])', 'має'),
     (r'(?<![\w])Повинн[оае](?![\w])', 'Має'), (r'(?<![\w])повинн[оае](?![\w])', 'має'), (r'(?<![\w])повинні(?![\w])', 'мають')]
def fix(t):
    for a, b in R: t = re.sub(a, b, t)
    return t
n = files = 0
for f in F:
    b = open(f, encoding='utf8', newline='').read(); t = fix(b)
    if t == b: continue
    files += 1
    for x, y in zip(b.split('\n'), t.split('\n')):
        if x != y: n += 1; print(f.replace(root + '/', ''), '|', re.sub(r'\s+', ' ', y.strip())[:170])
    if apply: open(f, 'w', encoding='utf8', newline='').write(t)
left = sum(len(re.findall(r'(?i)повин(?:но|на|не|ні|ен)(?![\w])', open(f, encoding='utf8').read())) for f in F) if apply else None
print(f'{root}: lines {n}, files {files}, applied {apply}, left {left}', file=sys.stderr)
