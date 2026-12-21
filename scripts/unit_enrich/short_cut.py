#!/usr/bin/env python3
"""short_cut.py <data dir> <pass dir>: takes the comparison sentences that a checker did not confirm out of the RU text and the sentence with the
same models out of the UK text; prints the remaining fact remarks. No AI. -> txt/repzz/tr_raw_01.txt"""
import sys, os, json
D, PD = sys.argv[1:3]; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.argv = ['x', D, PD, 'none']; exec(open(f'{ROOT}/scripts/unit_enrich/short_cmp.py').read().split("Q = '''")[0])
jl = lambda n: json.load(open(f'{D}/txt/{n}')) if os.path.exists(f'{D}/txt/{n}') else {}
a, b = jl('cmp_ai.json'), jl('cmp_spark.json'); yes = lambda v: v[1].lstrip('*_ ').upper().startswith('YES'); C = cmps(); out = {}; odd = []; n = 0
for p, l in C.items():
    t = list(T[p]); ch = False
    for s, m in l:
        v = [x[s] for x in (a, b) if s in x]
        if not v or all(yes(x) for x in v): continue
        if not CMP.search(s): odd.append((p, s, ' / '.join(x[1][:160] for x in v if not yes(x)))); continue
        i = 1 if s in t[1] else 0; u = [x for x in SPL.split(t[i + 2]) if {K(z) for z in RX.findall(x)} & set(m)]
        if len(u) != 1: odd.append((p, 'UK? ' + s, str(u)[:200])); continue
        t[i] = t[i].replace(s, '').replace('  ', ' ').strip(); t[i + 2] = t[i + 2].replace(u[0], '').replace('  ', ' ').strip(); ch = True; n += 1
    if ch: out[p] = t
os.makedirs(f'{D}/txt/repzz', exist_ok=True); open(f'{D}/txt/repzz/tr_raw_01.txt', 'w').write(''.join('\t'.join([p] + t) + '\n' for p, t in out.items()))
print(n, 'sentences out of', len(out), 'texts; shortest', sorted((len(t[0]) + len(t[1]), p) for p, t in out.items())[:12]); print('ODD'); [print(*x, sep=' | ') for x in odd]
json.dump(sorted(out), open(f'{D}/txt/repzz/ids.json', 'w'))
