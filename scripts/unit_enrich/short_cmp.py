#!/usr/bin/env python3
"""short_cmp.py <data dir> <pass dir> spark|files: the sentences that compare a model with another one, checked against the complete data of both.
A sentence stays only when both checkers say YES; short_final.py removes the others. -> txt/cmp_spark.json / txt/cmp/tr_in_NN.txt"""
import sys, os, json, re
D, PD, WHAT = sys.argv[1:4]; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.argv = ['x', D, PD, 'none']; exec(open(f'{ROOT}/scripts/unit_enrich/short_check.py').read().split("RULE = '''")[0])
import subprocess, concurrent.futures as cf
SPL = re.compile(r'(?<=[.!?])\s+(?=[A-Z\u0400-\u042f\u0490])')
CMP = re.compile(r'отлич|сравнен|тогда как|соседн|от нее|старш|младш|відмін|порівнян', re.I)
def cmps():
    o = {}
    for p, t in T.items():
        me = {K(m) for m in RX.findall(un(A[p]['d']['2']['name']))}
        for s in SPL.split(t[1]) + SPL.split(t[0]):
            m = [x for x in dict.fromkeys(K(m) for m in RX.findall(s)) if x not in me]
            if m: o.setdefault(p, []).append((s, m))
    return o
Q = '''A sentence of a product description compares this model with other models. Check every part of it against the complete data of ALL the models named.
Rules:
- "has / measures X, unlike model B": the data of this model show X, and the data of B (attributes, text and maker rows) do not show X anywhere.
- "does not have / measure X, unlike B": the data of B show X, and the data of this model do not show X anywhere.
- limits and numbers: both numbers are in the data and really differ in the way stated.
- when B is one of several models named, the statement must be true for each of them.
- when the data of one model are missing or poor, the answer is NO.
Think carefully, look for X under other names (English and Russian; resistance and low resistance, backlight, data storage, peak hold and so on).
Answer with one line: YES | short proof, or NO | what is wrong.
'''
def blk(p, s, m): return Q + f'\nTHIS MODEL\n{data(p, 4000)}' + ''.join(f'\n\n--- MODEL {x}\n' + (data(NM[x], 4000) if x in NM else 'no data') for x in m) + f'\n\nSENTENCE: {s}\n'
C = cmps()
if WHAT == 'spark':
    out = f'{D}/txt/cmp_spark.json'; R = json.load(open(out)) if os.path.exists(out) else {}
    todo = [(p, s, m) for p, l in C.items() for s, m in l if s not in R]
    def ask(z):
        r = subprocess.run(['python3', f'{ROOT}/tools/ask_spark.py', '-'], input=blk(*z), capture_output=True, text=True, timeout=300); return z, r.stdout.strip()
    with cf.ThreadPoolExecutor(5) as e:
        for (p, s, m), a in e.map(ask, todo):
            if a: R[s] = [p, a]; json.dump(R, open(out, 'w'), ensure_ascii=False)
    print(len(todo), 'asked;', sum(v[1].lstrip('* ').upper().startswith('YES') for v in R.values()), 'YES of', len(R))
elif WHAT == 'files':
    os.makedirs(f'{D}/txt/cmp', exist_ok=True); L = [(p, s, m) for p, l in C.items() for s, m in l]; I = {}; k = 0
    for i in range(0, len(L), 12):
        k += 1; b = []
        for j, (p, s, m) in enumerate(L[i:i + 12]): n = f'c{i + j:03d}'; I[n] = [p, s]; b.append(f'##### {n}\n' + blk(p, s, m)[len(Q):])
        open(f'{D}/txt/cmp/tr_in_{k:02d}.txt', 'w').write(Q.replace('Answer with one line: YES | short proof, or NO | what is wrong.', 'There are several tasks, each with its own id. Answer with ONE ```tsv code block, one line per task: id<TAB>YES or NO<TAB>short proof or what is wrong.') + '\n\n'.join(b) + '\n')
    json.dump(I, open(f'{D}/txt/cmp/ids.json', 'w'), ensure_ascii=False); print(len(L), 'sentences', k, 'files')
