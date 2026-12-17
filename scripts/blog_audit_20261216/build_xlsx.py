#!/usr/bin/env python3
"""Build the wave 1 workbook from articles.jsonl, Qwen results (res/<id>.json), my fact checks (factcheck.json),
UK meta (uk_meta.json) and the duplicate decisions (dups.json). Read-only for the shop DB.
Usage: python3 -I build_xlsx.py <work_dir> <out.xlsx> <pylib_dir>"""
import json, os, sys, re, collections
work, out, pylib = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, pylib)
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

A = {a["id"]: a for a in (json.loads(l) for l in open(os.path.join(work, "articles.jsonl")))}
R = {}
for f in os.listdir(os.path.join(work, "res")):
    if f.endswith(".json"):
        d = json.load(open(os.path.join(work, "res", f))); R[d["_id"]] = d
load = lambda n, default: json.load(open(os.path.join(work, n))) if os.path.exists(os.path.join(work, n)) else default
FC = load("factcheck.json", {})       # "<id>:<n>" -> {"status": ..., "note": ...}
UK = load("uk_meta.json", {})         # "<id>" -> {"h1": ..., "meta_title": ..., "meta_description": ...}
DUP = load("dups.json", [])           # list of dicts
dup_of = {}
for d in DUP:
    done = d.get("status", "").startswith("выполнено")
    for i in d["merge_ids"]: dup_of[i] = ("склеена в %d (ls)" if done else "склеить в %d") % d["keep_id"]
    dup_of.setdefault(d["keep_id"], "оставить (в неё %s)" % ", ".join(map(str, d["merge_ids"])))

wb = Workbook()
HEAD = Font(bold=True, color="FFFFFF"); FILL = PatternFill("solid", fgColor="4E7A1A")
WRAP = Alignment(wrap_text=True, vertical="top")
def sheet(title, cols, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(cols)
    for c in ws[1]: c.font = HEAD; c.fill = FILL; c.alignment = WRAP
    for r in rows: ws.append(r)
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment = WRAP
    ws.freeze_panes = "C2"; ws.auto_filter.ref = ws.dimensions
    return ws

verdict_ru = {"keep": "оставить", "fix": "точечно исправить", "rewrite": "переписать", "merge": "склеить"}
rows = []; fact_rows = []; old_rows = []; mq = collections.defaultdict(list)
for i in sorted(A, key=lambda i: -A[i]["views"]):
    a, r = A[i], R.get(i, {})
    s = r.get("seo", {}); fi = r.get("factual_issues", []) or []
    sev = collections.Counter(f.get("severity") for f in fi)
    confirmed = [k for k in range(len(fi)) if FC.get("%d:%d" % (i, k), {}).get("status") == "подтверждаю"]
    u = UK.get(str(i), {})
    if s.get("main_query"): mq[s["main_query"].strip().lower()].append(i)
    rows.append([i, a["views"], a["date"], a["blog_category"], a["name_ru"], a["url_ru"], a["url_uk"],
                 r.get("llm_trace"), r.get("usefulness"), r.get("catalog_match"),
                 (verdict_ru.get(r.get("verdict"), r.get("verdict")) or "") + (" *" if r.get("_verdict_fill") else ""), r.get("verdict_note"),
                 len(fi), len(confirmed), "да" if any(f.get("safety") for f in fi) else "",
                 ", ".join(a["models_not_in_catalog"]), dup_of.get(i, ""),
                 s.get("main_query"), "; ".join(s.get("extra_queries") or []), s.get("intent"),
                 s.get("h1"), s.get("meta_title"), len(s.get("meta_title") or ""), s.get("meta_description"), len(s.get("meta_description") or ""),
                 u.get("h1"), u.get("meta_title"), u.get("meta_description"),
                 a["meta_title_ru"], a["meta_description_ru"], r.get("usefulness_note"), r.get("catalog_note"),
                 " | ".join(r.get("llm_trace_quotes") or [])])
    for k, f in enumerate(fi):
        c = FC.get("%d:%d" % (i, k), {})
        fact_rows.append([i, a["views"], a["name_ru"], f.get("severity"), "да" if f.get("safety") else "", f.get("quote"), f.get("problem"), f.get("correct"), c.get("status", ""), c.get("note", "")])
    for f in r.get("outdated", []) or []:
        old_rows.append([i, a["views"], a["name_ru"], f.get("quote"), f.get("why")])

sheet("Статьи", ["id", "Просмотры", "Дата", "Рубрика", "Название RU", "URL RU", "URL UK", "Следы LLM 0-3", "Польза 0-3", "Каталог 0-3",
                 "Вердикт", "Почему", "Ошибок (Qwen)", "Ошибок подтверждено", "Опасные советы", "Модели не в каталоге", "Дубль",
                 "Основной запрос", "Доп. запросы", "Интент", "H1 RU (новый)", "meta_title RU (новый)", "Длина", "meta_description RU (новый)", "Длина",
                 "H1 UK (новый)", "meta_title UK (новый)", "meta_description UK (новый)", "meta_title RU (сейчас)", "meta_description RU (сейчас)",
                 "Польза: пояснение", "Каталог: пояснение", "Следы LLM: цитаты"], rows,
      [7, 9, 11, 16, 40, 30, 30, 8, 8, 8, 14, 45, 8, 9, 9, 20, 16, 30, 45, 10, 40, 45, 6, 55, 6, 40, 45, 55, 40, 55, 50, 50, 60])
sheet("Ошибки", ["id", "Просмотры", "Статья", "Важность", "Опасно", "Цитата", "В чем ошибка", "Как правильно", "Моя проверка", "Комментарий"],
      sorted(fact_rows, key=lambda r: (-r[1], r[0])), [7, 9, 35, 9, 8, 50, 55, 55, 14, 40])
sheet("Устаревшее", ["id", "Просмотры", "Статья", "Цитата", "Почему"], sorted(old_rows, key=lambda r: -r[1]), [7, 9, 40, 60, 60])
sheet("Дубли", ["Оставить id", "Оставить: название", "Просмотры", "Склеить id", "Просмотры", "Совпадение текста", "Что делать", "301 откуда -> куда", "Статус"],
      [[d["keep_id"], A[d["keep_id"]]["name_ru"], A[d["keep_id"]]["views"], ", ".join(map(str, d["merge_ids"])),
        ", ".join(str(A[m]["views"]) for m in d["merge_ids"]), d["similarity"], d["action"], "\n".join(d["redirects"]), d.get("status", "")] for d in DUP],
      [10, 45, 10, 10, 10, 12, 60, 70, 25])
can = [[q, len(ids), ", ".join(map(str, ids)), "\n".join("%d: %s (%d)" % (i, A[i]["name_ru"], A[i]["views"]) for i in ids)] for q, ids in mq.items() if len(ids) > 1]
sheet("Каннибализация", ["Основной запрос", "Статей", "id", "Статьи (просмотры)"], sorted(can, key=lambda r: -r[1]), [40, 8, 20, 90])
v = collections.Counter(r.get("verdict") for r in R.values())
merged = sum(1 for i in A if dup_of.get(i, "").startswith("склеена"))
summ = [["Статей в выгрузке (активные на 16.12)", len(A)], ["Из них уже склеены на ls (выключены)", merged], ["Проверено Qwen", len(R)],
        ["Вердикт: оставить", v.get("keep", 0)], ["Вердикт: точечно исправить", v.get("fix", 0)], ["Вердикт: переписать", v.get("rewrite", 0)], ["Вердикт: склеить", v.get("merge", 0)],
        ["Ошибок найдено Qwen", len(fact_rows)], ["Из них проверено мной (high и опасные)", sum(1 for r in fact_rows if r[8])],
        ["Подтверждаю", sum(1 for r in fact_rows if r[8] == "подтверждаю")], ["Частично", sum(1 for r in fact_rows if r[8] == "частично")],
        ["Не подтверждаю", sum(1 for r in fact_rows if r[8] == "не подтверждаю")],
        ["Статей с опасными советами (по Qwen)", sum(1 for r in rows if r[14] == "да")], ["Статей с моделями не из каталога", sum(1 for r in rows if r[15])],
        ["Вердикт со звездочкой: Qwen не дал его в основном ответе, добран отдельным коротким запросом", sum(1 for r in R.values() if r.get("_verdict_fill"))], ["Пар дублей", len(DUP)], ["Групп каннибализации", len(can)]]
ws = sheet("Сводка", ["Показатель", "Значение"], summ, [40, 12])
wb.remove(wb["Sheet"]); wb.move_sheet("Сводка", offset=-(len(wb.sheetnames) - 1))
wb.save(out); print("saved", out, len(rows), "articles", len(fact_rows), "issues")
