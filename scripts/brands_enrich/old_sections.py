#!/usr/bin/env python3
"""old_sections.py <run dir>: clean the old supplier sections left in descriptions (cards from other suppliers, e.g. RCS YIHUA,
never went through the Tcom text cleanup), applied to <run>/content.json in place after fixes.py.

Old sections are <h2> headings ending with ":" and spec tables:
  "Комплектация:" / "Комлектация:" (RU), "Комплектація:" (UK)  -> removed when the text has the new "Комплектация" section
  "Характеристики:", "Технические характеристики:" and <table>  -> removed when every number of the part is in the card's
                                                                   attributes (new rows of this run + current rows), else kept
  "Функциональные возможности:", "Особенности:"                 -> heading renamed "Дополнительные функции" (shop rule)
A card whose text the agent left empty gets its current text cleaned the same way. Kept parts are listed in old_sections.tsv.
"""
import html
import json
import os
import re
import sys

run = sys.argv[1]
C = json.load(open(os.path.join(run, 'content.json')))
J = json.load(open(os.path.join(run, 'jobs.json')))
KIT_NEW = {'2': 'Комплектация', '3': 'Комплектація'}
FUNC = {'2': 'Дополнительные функции', '3': 'Додаткові функції'}
KIT_OLD = re.compile(r'^(комплектация|комлектация|комплектація|комлектація|комплект поставки|комплект постачання)\s*:?$', re.I)
SPEC_OLD = re.compile(r'^(технические характеристики|характеристики|технічні характеристики)\s*:$', re.I)
FUNC_OLD = re.compile(r'^(функциональные возможности|особенности|функціональні можливості|особливості)\s*:$', re.I)
BLOCK = re.compile(r'(<h2>([^<]*)</h2>)(.*?)(?=<h2>|$)', re.S)


def nums(s):
    s = re.sub(r'<[^>]+>', ' ', html.unescape(s)).replace(',', '.')
    return {x.rstrip('0').rstrip('.') if '.' in x else x for x in re.findall(r'\d+(?:\.\d+)?', s)}


def clean(text, l, have, rep, pid):
    t = html.unescape(text)
    tables = re.findall(r'<table.*?</table>', t, re.S)
    for tb in tables:                                   # a table outside a section
        miss = nums(tb) - have
        if miss: rep.append((pid, l, 'table kept', ' '.join(sorted(miss))[:120]))
        else: t = t.replace(tb, '')
    has_new_kit = re.search(r'<h2>%s</h2>' % KIT_NEW[l], t) is not None
    out = []
    for m in BLOCK.finditer(t):
        head, title, body = m.group(1), m.group(2).strip(), m.group(3)
        if KIT_OLD.match(title) and title != KIT_NEW[l]:
            if has_new_kit: continue
            out.append('<h2>%s</h2>' % KIT_NEW[l] + body); continue
        if SPEC_OLD.match(title):
            miss = nums(body) - have
            if miss: rep.append((pid, l, 'specs kept: ' + title, ' '.join(sorted(miss))[:120])); out.append(head + body)
            continue
        if FUNC_OLD.match(title):
            out.append('<h2>%s</h2>' % FUNC[l] + body); continue
        if not re.sub(r'<[^>]+>|\s', '', body):        # an empty section (heading only)
            continue
        out.append(head + body)
    first = t[:t.find('<h2>')] if '<h2>' in t else t
    res = first + ''.join(out)
    res = re.sub(r'(<p>\s*</p>|\n{3,})', '', res).strip()
    return res


# numbers of old parts that are supplier typos, read by hand: the part may go (c4)
FORCE = {'895800': {'213.5'},   # "213.5*15*10 см" for a 13.5 cm station
         '895795': {'530'}}     # "200-530" against the maker's 200-500 C
rep, n = [], 0
for pid, c in C.items():
    j = J[pid]
    have = set()
    for a in c['attrs']: have |= nums(a[2]) | nums(a[0])
    for a in j['cur_attrs']: have |= nums(a[3]) | nums(a[1])
    have |= FORCE.get(pid, set())
    have |= nums(j['name'])
    for l, k in (('2', 'cur_text_ru'), ('3', 'cur_text_uk')):
        src = (c.get('desc') or {}).get(l) or j[k] or ''
        new = clean(src, l, have, rep, pid)
        if html.unescape(src).strip() != new:
            c.setdefault('desc', {})[l] = new; n += 1
json.dump(C, open(os.path.join(run, 'content.json'), 'w'), ensure_ascii=False, indent=1)
with open(os.path.join(run, 'old_sections.tsv'), 'w') as h:
    for r in rep: h.write('\t'.join(r) + '\n')
print(n, 'texts cleaned;', len(rep), 'parts kept (old_sections.tsv)')
