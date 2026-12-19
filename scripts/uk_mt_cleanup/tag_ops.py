#!/usr/bin/env python3
"""For final_td.tsv fixes of cells that hold inner tags (td_cells.tsv plain=0), add a 4th column
"ops:" + JSON list of [old_phrase, new_phrase, count in old text] from a word diff of old and new text.
apply_td.php replaces every occurrence inside the cell HTML when the HTML holds the same count.
Usage: python3 tag_ops.py"""
import csv, difflib, json, re
manual = [l.rstrip('\n').split('\t') for l in list(open('manual_ops.tsv', encoding='utf-8'))[1:]]  # prefix, ops json (no counts)
nonplain = {r[3] for r in csv.reader(open('td_cells.tsv', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE) if r[2] == '0'}
rows = [l.rstrip('\n').split('\t') for l in open('final_td.tsv', encoding='utf-8')]
out = [rows[0]]; bad = 0
for r in rows[1:]:
    old, new = r[0], r[1]; r = r[:3]
    if len(r) > 3: r = r[:3]
    if old in nonplain:
        a, b = old.split(' '), new.split(' '); ops = []; pairs = []
        man = [json.loads(m[1]) for m in manual if old.startswith(m[0])]
        for tag, i1, i2, j1, j2 in ([] if man else difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()):
            if tag == 'equal': continue
            o = ' '.join(a[i1:i2]); n = ' '.join(b[j1:j2])
            if not o: o = a[i1 - 1] if i1 else a[0]; n = (o + ' ' + n) if i1 else (n + ' ' + o)  # pure insert: anchor on a neighbour word
            # same word count: word-by-word pairs, so a phrase cut by a tag still matches
            sub = list(zip(o.split(' '), n.split(' '))) if len(o.split(' ')) == len(n.split(' ')) else [(o, n)]
            for p in sub:
                if p[0] != p[1] and p not in pairs: pairs.append(p)
        if man: pairs = [tuple(x) for x in man[0] if x[0] != x[1]]
        # longest phrase first; each count is taken on the text with the previous replacements applied
        # (whole-word match, like apply_td.php); the simulated result must equal the new text
        cur = old
        for o, n in sorted(pairs, key=lambda x: -len(x[0])):
            rx = re.compile(r'(?<![^\W_])' + re.escape(o) + r'(?![^\W_])')
            k = len(rx.findall(cur))
            if k: ops.append([o, n, k]); cur = rx.sub(lambda _: n, cur)
        if cur != new: bad += 1; print('no clean ops:', old[:80]); continue
        r.append('ops:' + json.dumps(ops, ensure_ascii=False))
    out.append(r)
open('final_td.tsv', 'w', encoding='utf-8').write('\n'.join('\t'.join(r) for r in out) + '\n')
print(sum(1 for r in out[1:] if len(r) > 3), 'fixes with tag ops')
