#!/usr/bin/env python3
"""Verify unchecked wave-1 Qwen findings (articles with empty 'my check' column) with the browser panel.
Batches of findings go to AI Studio, ChatGPT and Grok in parallel; raw answers are saved per batch (resumable).
Usage: python3 verify_w1.py [batch_size]   -> vw1/findings.json, vw1/b_NN.txt"""
import sys, os, re, html, json, zipfile, time
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp

XLSX = "/var/www/ls.radio-shop.com.ua/save/reports/blog_audit_wave1_20261217.xlsx"
DONE = {267, 266, 244, 80, 273, 216, 173, 248, 207, 107, 278, 235, 9, 232, 118}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vw1")
BS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
os.makedirs(OUT, exist_ok=True)


def rows(z, n):
    out = []
    for row in re.findall(r'<row[^>]*>(.*?)</row>', z.read(n).decode(), re.S):
        d = {}
        for a, b in re.findall(r'<c ([^>]*)>(.*?)</c>', row, re.S):
            col = re.search(r'r="([A-Z]+)\d+"', a).group(1)
            v = re.search(r'<v>(.*?)</v>', b, re.S)
            d[col] = html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', b, re.S))) if 'inlineStr' in a else (v.group(1) if v else '')
        out.append(d)
    return out


z = zipfile.ZipFile(XLSX)
s3 = rows(z, 'xl/worksheets/sheet3.xml')
by = {}
for r in s3[1:]:
    if r.get('A', '').isdigit():
        by.setdefault(int(r['A']), []).append(r)
items = []
for aid, lst in by.items():
    if aid in DONE or any(x.get('I') for x in lst):
        continue
    for x in lst:
        items.append({"n": len(items) + 1, "id": aid, "views": int(float(x.get('B') or 0)), "title": x.get('C', ''),
                      "imp": x.get('D', ''), "quote": x.get('F') or (x.get('E', '') if x.get('E') not in ('да', 'нет') else ''), "error": x.get('G', ''), "fix": x.get('H', '')})
json.dump(items, open(os.path.join(OUT, "findings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(items), "findings,", len({i["id"] for i in items}), "articles", flush=True)

HEAD = """Ты технический редактор-эксперт (электроника, электрика, инструмент, аккумуляторы, Украина). Другая модель проверила статьи блога интернет-магазина и нашла в них возможные ошибки. Твоя задача - проверить КАЖДУЮ находку: действительно ли цитата из статьи содержит фактическую ошибку, и верно ли предложенное исправление.

Для каждой находки дай вердикт:
- ПОДТВЕРЖДАЮ - в цитате есть фактическая ошибка, исправление в целом верное;
- ЧАСТИЧНО - ошибка есть, но исправление неточное или преувеличено, либо цитата неточна, но не ошибочна;
- НЕ ПОДТВЕРЖДАЮ - цитата верна или допустима (упрощение для бытового читателя, стилистика, вкусовщина), находка ложная.
Не выдумывай: если не уверен, ставь ЧАСТИЧНО и так и пиши. Оценивай только факты, не стиль.

Формат ответа: обычный текст, НЕ блок кода, без таблиц и заголовков; по одной строке на находку, без пропусков, в порядке номеров:
N|ВЕРДИКТ|причина до 25 слов (если исправление неверно - как правильно)

Находки:
"""


def fmt(i):
    return "%d. Статья: %s\n   Цитата: %s\n   Найденная ошибка: %s\n   Предложенное исправление: %s" % (
        i["n"], i["title"], i["quote"], i["error"], i["fix"])


batches = [items[k:k + BS] for k in range(0, len(items), BS)]
for bi, b in enumerate(batches, 1):
    fn = os.path.join(OUT, "b_%02d.txt" % bi)
    if os.path.exists(fn) and os.path.getsize(fn) > 500 and "FAIL" not in open(fn, encoding="utf-8").read():
        continue
    t = time.time()
    res = bp.run(HEAD + "\n\n".join(fmt(i) for i in b), timeout=600)
    with open(fn, "w", encoding="utf-8") as fh:
        for label, r in res:
            fh.write("=" * 60 + "\n[%s] %.1fs\n" % (label, r["dt"]))
            fh.write((r["text"] if r["ok"] else "FAIL: " + r["err"]) + "\n")
    print("batch %d/%d n=%d-%d %.0fs %s" % (bi, len(batches), b[0]["n"], b[-1]["n"], time.time() - t,
          " ".join("%s:%s" % (l.split()[0], "ok" if r["ok"] else "FAIL") for l, r in res)), flush=True)
print("ALLDONE", flush=True)
