#!/usr/bin/env python3
"""Translate the new RU SEO fields (h1, meta_title, meta_description) of wave 1 into Ukrainian with Vertex Gemini.
Read-only for the shop DB. Results are merged into <work_dir>/uk_meta.json; ids already there are skipped.
Usage: python3 -I translate_meta.py <work_dir> [--model=gemini-3.8-flash] [--batch=25]"""
import json, os, re, subprocess, sys

work = sys.argv[1]
model = next((a[8:] for a in sys.argv if a.startswith("--model=")), "gemini-3.8-flash")
batch = next((int(a[8:]) for a in sys.argv if a.startswith("--batch=")), 25)
ASK = "/var/www/ls.radio-shop.com.ua/tools/ask_gemini.py"

PROMPT = """Translate the SEO fields of shop blog articles from Russian into Ukrainian.
Rules:
- Modern Ukrainian, 2019 orthography, no russisms and no calques (for example "вимірювати", not "міряти" in technical text;
  "паяльник", "мультиметр", "кліщі струмовимірювальні" as in Ukrainian technical usage).
- Keep the meaning, the main search phrase and the structure. Keep brand and model names unchanged.
- meta_title keeps the tail " - магазин Radio Shop" unchanged and stays at most 80 characters.
- meta_description stays 130-160 characters and ends with " ✓ Читайте у статті!".
- Plain double quotes " and a plain hyphen - only; no typographic quotes, no long or short dashes.
Answer with ONE JSON object only: {"<id>": {"h1": "...", "meta_title": "...", "meta_description": "..."}, ...}
for every id of the input, nothing else.

INPUT:
"""


def ask(payload):
    p = subprocess.run([sys.executable, ASK, "-", "--model", model], input=PROMPT + json.dumps(payload, ensure_ascii=False, indent=1),
                       capture_output=True, text=True, timeout=900)
    m = re.search(r"\{.*\}", p.stdout, flags=re.S)
    return json.loads(m.group(0)) if m else None


res_dir = os.path.join(work, "res")
src = {}
for f in os.listdir(res_dir):
    if f.endswith(".json"):
        r = json.load(open(os.path.join(res_dir, f)))
        s = r.get("seo") or {}
        if s.get("meta_title"):
            src[str(r["_id"])] = {k: s.get(k, "") for k in ("h1", "meta_title", "meta_description")}
out_path = os.path.join(work, "uk_meta.json")
done = json.load(open(out_path)) if os.path.exists(out_path) else {}
todo = sorted((i for i in src if i not in done), key=int)
print("to translate:", len(todo), flush=True)
for n in range(0, len(todo), batch):
    part = {i: src[i] for i in todo[n:n + batch]}
    for attempt in range(3):
        try:
            got = ask(part)
        except Exception as e:
            got = None
        if got:
            ok = {i: got[i] for i in part if isinstance(got.get(i), dict) and got[i].get("meta_title")}
            done.update(ok)
            json.dump(done, open(out_path, "w"), ensure_ascii=False, indent=1)
            print("batch", n // batch + 1, "ok", len(ok), "of", len(part), flush=True)
            if len(ok) == len(part):
                break
            part = {i: part[i] for i in part if i not in ok}
    else:
        print("batch", n // batch + 1, "left untranslated:", ",".join(part), flush=True)
print("total translated:", len(done))
