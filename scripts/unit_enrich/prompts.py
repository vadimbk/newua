#!/usr/bin/env python3
"""prompts.py <dir>: prompt files for tools/aistudio_translate.py from strings.tsv: only what is used by the plan and is not
in tm.tsv yet. Result: tr_in_NN.txt; answers are read by tm_add.py into tm.tsv (kind, en, ru, uk)."""
import json, os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from units import left
D = sys.argv[1]; LIM = int(sys.argv[2]) if len(sys.argv) > 2 else 7000
F = json.load(open(f'{D}/facts.json')); C = json.load(open(f'{D}/class.json'))
tm = {tuple(l.split('\t')[:2]) for l in open(f'{D}/tm.tsv')} if os.path.exists(f'{D}/tm.tsv') else set()
for x in glob.glob(f'{D}/tr[0-9]*/tr_ids.json'):  # batches already sent
    if len(sys.argv) > 3 and x.split('/')[-2] in sys.argv[3].split(','): tm |= {tuple(v) for v in json.load(open(x)).values()}
Q = {}
for pid, f in F.items():
    full = C[pid][0] == 'replace'; miss = set(C[pid][5]) if C[pid][0] == 'append' else set()
    for i, (a, b) in enumerate(f['rows']):
        if '°F' in b and '°C' not in b: continue
        if full or i in miss: Q[('p', a)] = 1
        if left(b) and (full or i in miss or re.search(r'accessor|power|battery|connect|display|safety', a, re.I)): Q[('v', b)] = 1
    if full:
        for s in f['intro']: Q[('i', s)] = 1
        for s in f['feat'][:24]:
            if len(s) < 420: Q[('f', s)] = 1
Q = [k for k in Q if k not in tm]
RULES = '''You translate product data of UNI-T measuring instruments for the online shop Radio-Shop (Ukraine) from English into Russian and Ukrainian.
Each input line: id<TAB>English text. Answer with ONE ```tsv code block, one line per input line, same order: id<TAB>Russian<TAB>Ukrainian. No comments, no lines left out.
Rules:
- Exact technical meaning, no additions, no advertising beyond the source. Keep all numbers, ranges, model names and codes unchanged.
- Decimal comma (0,5%), units in Cyrillic (мВ, В, мА, А, Ом, кОм, МОм, нФ, мкФ, Гц, кГц, МГц, Вт, мм, г, кг, дБм, °C). Drop Fahrenheit values when a Celsius value is given.
- Lines of kind p are names of characteristics: short noun phrase, starts with a capital letter. Lines of kind v are values: short, no final full stop. Kind f: feature bullets, short, no final full stop unless there are two sentences. Kind i: full sentences, end with a full stop.
- Use only straight quotes ("), a plain hyphen (-), no typographic quotes or dashes.
- Terms RU/UK: data hold = удержание показаний / утримання показань; auto power off = автоотключение / автовимкнення; continuity = прозвонка цепи / продзвонювання кола; test leads = измерительные щупы / вимірювальні щупи; clamp meter = токоизмерительные клещи / струмовимірювальні кліщі; true RMS = True RMS; NCV = бесконтактное определение напряжения (NCV) / безконтактне визначення напруги (NCV); LCD = ЖК-дисплей / РК-дисплей; backlight = подсветка / підсвічування; resolution = разрешение / роздільна здатність; accuracy = погрешность / похибка (when a +- value follows) ; bandwidth = полоса пропускания / смуга пропускання; memory depth = глубина памяти / глибина пам'яті; sample rate = частота дискретизации / частота дискретизації; jaw = губки клещей / губки кліщів; manual = инструкция / інструкція; carrying bag = чехол / чохол.
- Ukrainian must be natural literary Ukrainian, not a word-for-word copy of the Russian: "є" not "являється", "під час" not "при" + verbal noun, "у разі", "має бути" not "повинно", "увімкнути / вимкнути".

Input:
'''
for x in glob.glob(f'{D}/tr_in_*.txt'): os.remove(x)
n = 0; buf = []; size = 0; ids = {}
def flush():
    global n, buf, size
    if buf: n += 1; open(f'{D}/tr_in_{n:02d}.txt', 'w').write(RULES + '\n'.join(buf) + '\n'); buf = []; size = 0
for i, (k, s) in enumerate(Q):
    ident = f'{k}{i:04d}'; ids[ident] = [k, s]; buf.append(f'{ident}\t{s}'); size += len(s) + 12
    if size > LIM: flush()
flush(); json.dump(ids, open(f'{D}/tr_ids.json', 'w'), ensure_ascii=False)
from collections import Counter
print(len(Q), 'texts', Counter(k for k, _ in Q), sum(len(s) for _, s in Q), 'chars', n, 'files')
