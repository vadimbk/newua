#!/usr/bin/env python3
"""Wave 1 screening of blog articles with the local Qwen on the DGX Spark (no third-party vendor).
One request per article; the answer is a JSON object (scores, factual issues with exact quotes, SEO core and meta draft).
Usage: python3 -I screen_qwen.py <articles.jsonl> <out_dir> [--ids=1,2] [--workers=4]
Results: <out_dir>/<id>.json (raw answer kept in <id>.raw.txt when JSON parsing fails). Existing results are skipped."""
import json, os, re, sys, time, urllib.request, concurrent.futures as cf

ROOT = "/var/www/ls.radio-shop.com.ua"
env = {}
for line in open(os.path.join(ROOT, ".env")):
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1); env[k.strip()] = v.strip().strip('"').strip("'")
URL, KEY = env["SPARK_BASE_URL"].rstrip("/"), env["SPARK_API_KEY"]

PROMPT = """You review one blog article of Radio-Shop, a Ukrainian online shop of electronics, measuring instruments, soldering
equipment and tools. Answer with ONE JSON object only, no prose around it. All text values in Russian only, no English words.

Evaluate:
1. llm_trace 0-3: how strongly the text reads as unedited LLM output (template structure, empty phrases like
   "надежный помощник", "широкий выбор", "в современном мире", keyword stuffing with broken grammar). Give up to 3 exact quotes.
2. usefulness 0-3: does a reader get concrete, correct, actionable information (numbers, steps, criteria), or is it water.
3. catalog_match 0-3: do the products the article recommends exist in the shop. Use the CATALOG DATA below:
   product_block and linked_products are real shop products (active=0 means disabled, qty=0 means out of stock);
   models_not_in_catalog are model names from the text that the shop does not sell.
4. factual_issues: only statements you are CONFIDENT are technically wrong or dangerous. For each: exact quote copied from the
   text, what is wrong, how it should be, severity high|medium|low, safety true when following it can hurt a person or
   equipment. Do not flag style. Do not invent quotes. Empty list when nothing is clearly wrong.
5. outdated: statements tied to time (prices in UAH or USD, "в этом году", year ratings, models that are long discontinued).
6. seo: the search demand this article can rank for, derived from its title, URL and text. The article may already get
   search traffic: if the current title and URL target a query (for example "ампераж аккумулятора"), keep that wording as
   main_query and in h1/meta_title, and put alternatives into extra_queries. Never swap the topic of an existing page.
   main_query (the main search phrase, natural Russian as people type it), extra_queries (3-8 related phrases),
   intent (how-to | choice | rating | review | explainer | other),
   h1 (article title, natural, may keep the current one),
   meta_title in the form "<topic phrase with the main query>: <short refinement> - магазин Radio Shop", at most 80 characters,
   meta_description 130-160 characters: a question or statement with the main query, what the article explains, ending with
   " ✓ Читайте в статье!".
   Plain quotes " only, plain hyphen - only, no typographic quotes or long dashes.
7. verdict: keep (fine) | fix (point fixes) | rewrite (useless or wrong at its core) | merge (duplicates another topic) ;
   verdict_note: one sentence why.

JSON keys exactly: llm_trace, llm_trace_quotes, usefulness, usefulness_note, catalog_match, catalog_note, factual_issues
(list of {{quote, problem, correct, severity, safety}}), outdated (list of {{quote, why}}), seo ({{main_query, extra_queries,
intent, h1, meta_title, meta_description}}), verdict, verdict_note.

ARTICLE id={id}, published {date}, views {views}, blog category: {cat}
Current title (H1): {name}
Current URL: {url}
Current meta_title: {mt}
Current meta_description: {md}

CATALOG DATA:
product_block: {pb}
linked_products: {lp}
models_not_in_catalog: {unk}

TEXT (## = H2, ### = H3, [PRODUCT BLOCK] = place of the product block):
{text}
"""


def ask(prompt, think=True, max_tokens=12000):
    payload = {"model": "qwen4", "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "temperature": 0.2}
    if not think:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(URL + "/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        d = json.load(r)
    return d["choices"][0]["message"].get("content") or "", d["choices"][0].get("finish_reason")


def parse(txt):
    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S).strip()
    m = re.search(r"\{.*\}", txt, flags=re.S)
    return json.loads(m.group(0)) if m else None


def run(a, out):
    path = os.path.join(out, "%d.json" % a["id"])
    if os.path.exists(path):
        return a["id"], "skip"
    short = lambda lst: [{k: v for k, v in p.items() if k in ("name", "active", "qty")} for p in lst]
    prompt = PROMPT.format(id=a["id"], date=a["date"], views=a["views"], cat=a["blog_category"], name=a["name_ru"], url=a["url_ru"] or "-",
                           mt=a["meta_title_ru"], md=a["meta_description_ru"], pb=json.dumps(short(a["product_block"]), ensure_ascii=False),
                           lp=json.dumps(short(a["linked_products"]), ensure_ascii=False), unk=", ".join(a["models_not_in_catalog"]) or "-",
                           text=a["text"])
    t = time.time()
    for attempt in range(3):
        try:
            txt, fin = ask(prompt, max_tokens=int(os.environ.get("QWEN_MAXTOK", "12000")))
            obj = parse(txt)
            if obj is not None:
                obj["_id"] = a["id"]; obj["_sec"] = round(time.time() - t); obj["_finish"] = fin
                json.dump(obj, open(path, "w"), ensure_ascii=False, indent=1)
                return a["id"], "ok %ds" % (time.time() - t)
            open(os.path.join(out, "%d.raw.txt" % a["id"]), "w").write(txt)
        except Exception as e:
            err = str(e)
            time.sleep(10)
    return a["id"], "FAIL"


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    ids = next((set(int(x) for x in s[6:].split(",")) for s in sys.argv if s.startswith("--ids=")), None)
    workers = next((int(s[10:]) for s in sys.argv if s.startswith("--workers=")), 4)
    arts = [json.loads(l) for l in open(src)]
    if ids:
        arts = [a for a in arts if a["id"] in ids]
    arts.sort(key=lambda a: -a["views"])
    with cf.ThreadPoolExecutor(workers) as ex:
        for i, (aid, st) in enumerate(ex.map(lambda a: run(a, out), arts), 1):
            print("%d/%d %d %s" % (i, len(arts), aid, st), flush=True)


if __name__ == "__main__":
    main()
