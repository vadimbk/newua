#!/usr/bin/env python3
"""short_check.py <data dir> <pass dir> spark|files: every claim of the new short descriptions against ALL data of the card (attributes, first text,
maker's rows, features) and of the models it is compared with. spark: local Qwen, 4 at a time -> txt/chk_spark.json; files: prompts for
AI Studio txt/chk/tr_in_NN.txt (answers tsv)."""
import json, re, sys, html, glob, os, subprocess, concurrent.futures as cf
D, PD, MODE = sys.argv[1:4]; A = json.load(open(f'{PD}/cards_ls.json')); O = json.load(open(f'{D}/cards_ls_0.json')); F = json.load(open(f'{D}/facts.json')); S = json.load(open(f'{D}/txt/ids.json'))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.argv = ['x', D, PD]; import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open(f'{ROOT}/scripts/unit_enrich/short_apply.py').read().split("bad = []; ok = []")[0])
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t)))).strip()
ACC = json.load(open(f'{D}/txt/acc.json')) if os.path.exists(f'{D}/txt/acc.json') else {}
def data(p, lim):
    at = '; '.join(f'{v["2"][0].strip()}: {v["2"][1]}' for v in (A[p]['a'] or {}).values() if '2' in v); f = F.get(p, {})
    x = f'NAME: {un(A[p]["d"]["2"]["name"])}\nATTRIBUTES: {at[:lim]}\nSHOP TEXT BEFORE: {un(O[p]["d"]["2"]["description"])[:lim]}'
    if p in ACC: x += '\nMAKER ACCESSORY PAGE: ' + ACC[p][:1200]
    if f: x += '\nMAKER ROWS: ' + '; '.join(f'{a} = {b}' for a, b in f['rows'])[:lim] + '\nMAKER TEXT: ' + (' '.join(f['intro']) + ' ' + '; '.join(f['feat']))[:lim]
    return x
RX = re.compile(r'\b(?:UTi|UT|LM|UPO|MSO|UDP|UTG|UTD|UTP|UTL)[\- ]?[A-Z]?\d[\w+\-]*'); K = lambda s: re.sub(r'[ \-]', '', s).upper()
NM = {}
for q in A:
    for m in RX.findall(un(A[q]['d']['2']['name'])): NM.setdefault(K(m), q)
def block(p):
    t = T[p]; me = {K(m) for m in RX.findall(un(A[p]['d']['2']['name']))}; o = [m for m in dict.fromkeys(K(m) for m in RX.findall(t[0] + ' ' + t[1])) if m not in me and m in NM][:2]
    return data(p, 2600) + ''.join(f'\n--- COMPARED MODEL {m}:\n' + data(NM[m], 1500) for m in o) + f'\n=== NEW TEXT RU: {t[0]} {t[1]}\n=== NEW TEXT UK: {t[2]} {t[3]}'
RULE = '''You check product descriptions of measuring instruments for wrong facts. Below are all data of a product and a NEW TEXT written from them.
Go through every statement of the new text. Report a statement when:
- WRONG: it contradicts the data (value, function, limit, kit, purpose, comparison with another model);
- ABSENT: it states a concrete property, function, material, standard, accessory or limit of THIS product that is nowhere in the data.
Do not report: general knowledge about what such an instrument is used for and who uses it, usual benefits of a function that is in the data, wording, style, omissions, rounding, a different word for the same thing. Data in English and Russian are equally valid. The Ukrainian text is reported only when its meaning differs from the Russian one.
'''
if MODE == 'spark':
    out = f'{D}/txt/chk_spark.json'; R = json.load(open(out)) if os.path.exists(out) else {}
    def ask(p):
        q = RULE + 'Answer with one line per problem: WRONG or ABSENT | the quoted words of the new text | what the data say (short). When there is nothing to report answer exactly: OK\n\n' + block(p)
        r = subprocess.run(['python3', f'{ROOT}/tools/ask_spark.py', '-'], input=q, capture_output=True, text=True, timeout=300); return p, r.stdout.strip(), r.stderr[-200:]
    todo = [p for p in T if R.get(p, {}).get('t') != T[p]][:int(os.environ.get('N', 999))]
    with cf.ThreadPoolExecutor(4) as e:
        for p, a, err in e.map(ask, todo):
            if a: R[p] = {'t': T[p], 'a': a}
            else: print('no answer', p, err)
            json.dump(R, open(out, 'w'), ensure_ascii=False)
    print(len(todo), 'asked', sum(r['a'].strip() == 'OK' for r in R.values()), 'ok of', len(R))
else:
    os.makedirs(f'{D}/txt/chk', exist_ok=True); json.dump(T, open(f'{D}/txt/texts_checked.json', 'w'), ensure_ascii=False); L = [p for p in S if p in T]; k = 0
    for i in range(0, len(L), 8):
        k += 1; open(f'{D}/txt/chk/tr_in_{k:02d}.txt', 'w').write(RULE + 'Answer with ONE ```tsv code block: one line per problem, fields divided by TAB: product id, WRONG or ABSENT, the quoted words, what the data say (short). For a product without problems one line: id<TAB>OK. Every product must be in the answer.\n\n' + '\n\n'.join(f'##### PRODUCT {p}\n' + block(p) for p in L[i:i + 8]) + '\n')
    print(k, 'files')
