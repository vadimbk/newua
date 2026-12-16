#!/usr/bin/env python3
"""Translate RU markdown files to Ukrainian through the AI Studio tab only (model as set in the window)."""
import sys, os, time
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp

SITE = dict(bp.AISTUDIO)
SITE["answers"] = ('(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();if(!t)return [];'
    'const m=(document.querySelector("ms-model-selector, .model-selector-card")||{}).innerText||"";'
    'const c=[...t.querySelectorAll("ms-code-block code, pre code, code")].filter(x=>!x.closest("ms-thought-chunk"));'
    'const txt=c.length?c.map(x=>x.textContent).sort((a,b)=>b.length-a.length)[0]:"";'
    'return [[m.split("\\n")[0].trim()||"model",txt]]})()')
head = open(os.path.join(os.path.dirname(__file__), "prompt_translate.txt"), encoding="utf-8").read()
with bp.Tunnel() as tunnel:
    bp.ensure_browser(tunnel)
    for src in sys.argv[1:]:
        dst = os.path.join("uk", os.path.basename(src))
        prompt = head + "\n\n" + open(src, encoding="utf-8").read()
        t = time.time()
        rows = bp.run_site(tunnel, SITE, prompt, 600)
        for label, r in rows:
            if r["ok"]:
                txt = r["text"].strip()
                import re as _re
                m = _re.search(r"```(?:markdown|md)?\s*\n(.*?)\n```", txt, _re.S)
                txt = m.group(1) if m else txt
                open(dst, "w", encoding="utf-8").write(txt.strip() + "\n")
            print(src, label, "ok" if r["ok"] else "FAIL " + r["err"], "%.0fs" % (time.time() - t), flush=True)
