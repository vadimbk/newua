#!/usr/bin/env python3
"""Product tags: collect words of the wrong language in UK and RU tags, with context, and pack them for AI Studio.
Usage: tags_words.py <dump.jsonl: id, st, rt, ut, rn, un>; writes data/tags/words.json and tr/tr_in_tags_*.txt"""
import json, re, sys, os, collections, html
import lang
D = os.path.dirname(os.path.abspath(__file__)); m = lang.load(); W = lang.words
B = [json.loads(l) for l in open(sys.argv[1], encoding='utf8')]
ctx = {'uk': {}, 'ru': {}}; cnt = {'uk': collections.Counter(), 'ru': collections.Counter()}
names = collections.Counter(w for j in B for w in set(W(j['un'])))
pair = collections.defaultdict(collections.Counter)
def near(t, w):
    i = max(0, t.lower().find(w)); return t[max(0, i - 25):i + len(w) + 25]
for j in B:
    for k, f in (('uk', 'ut'), ('ru', 'rt')):
        for w in set(W(j[f])):
            cnt[k][w] += 1; c = ctx[k].setdefault(w, []); (len(c) < 2) and c.append(near(j[f] or '', w) + ' / ' + (j['un'] if k == 'uk' else j['rn'] or '')[:70])
    a, b = (j['rt'] or '').split(','), (j['ut'] or '').split(',')
    if len(a) == len(b):
        for x, y in zip(a, b):
            x, y = W(x), W(y)
            if len(x) == len(y):
                for p, q in zip(x, y): pair[p][q] += 1
def uk_word(w): return m.get(w) == 'uk' or (lang.UK.search(w) and not lang.RU.search(w))
out = []
for w, n in cnt['uk'].items():
    ru = m.get(w) == 'ru' or lang.RU.search(w)
    if ru or (not uk_word(w) and not names[w]): out.append({'dir': 'ru-uk', 'w': w, 'n': n, 'ctx': ctx['uk'][w], 'pair': pair[w].most_common(3), 'sure': bool(ru)})
for w, n in cnt['ru'].items():
    if uk_word(w): out.append({'dir': 'uk-ru', 'w': w, 'n': n, 'ctx': ctx['ru'][w], 'pair': [], 'sure': True})
out.sort(key=lambda x: (x['dir'], -x['n']))
for i, x in enumerate(out): x['id'] = f'u{i + 1}'
json.dump(out, open(D + '/data/tags/words.json', 'w'), ensure_ascii=False, indent=0)
HEAD = {'ru-uk': 'Це окремі слова з українських тегів товарів магазину інструментів і електроніки. Частина слів російські, частина вже українські. Для кожного рядка поверни правильне українське слово в тій самій формі (число, відмінок, рід) з урахуванням контексту в атрибуті ctx. Якщо слово вже правильне українське, поверни його без змін. Скорочення, обрізані шматки слів та одиниці виміру не розшифровуй: поверни як є або українською літерою.',
        'uk-ru': 'Это отдельные слова из русских тегов товаров магазина инструментов и электроники, попавшие туда на украинском. Для каждой строки верни правильное русское слово в той же форме с учетом контекста в атрибуте ctx. Если слово уже правильное русское, верни его без изменений.'}
RULE = '\nФормат відповіді: рівно <p id="uN">слово</p> для КОЖНОГО рядка, ті самі id, той самий порядок, без атрибута ctx, без пояснень, малими літерами.\n\n'
n = 0
for d in HEAD:
    L = [x for x in out if x['dir'] == d]
    for i in range(0, len(L), 205):
        n += 1; open(f'{D}/tr/tr_in_tags_{n:02d}.txt', 'w').write(HEAD[d] + RULE + '\n'.join(f'<p id="{x["id"]}" ctx="{html.escape(re.sub(r"[<>]", " ", x["ctx"][0]), quote=True)}">{x["w"]}</p>' for x in L[i:i + 205]) + '\n')
print(collections.Counter((x['dir'], x['sure']) for x in out), 'prompts', n)
