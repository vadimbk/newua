#!/usr/bin/env python3
"""Send translation prompts (tr_in_pN.txt) to AI Studio in the VM 111 browser, save the code block to tr_raw_pN.txt.
Usage (from the article dir): python3 ../tr_aistudio.py tr_in_p1.txt tr_in_p2.txt"""
import sys, os, json
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp
SITE = dict(bp.AISTUDIO)
SITE["answers"] = ('(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();if(!t)return [];'
    'const c=[...t.querySelectorAll("ms-code-block code, pre code")].filter(x=>!x.closest("ms-thought-chunk")).map(x=>x.textContent);'
    'const code=c.sort((a,b)=>b.length-a.length)[0]||"";'
    'return code?[["model",JSON.stringify({code:code})]]:[]})()')
with bp.Tunnel() as t:
    bp.ensure_browser(t)
    for src in sys.argv[1:]:
        out = src.replace("tr_in_", "tr_raw_")
        rows = bp.run_site(t, SITE, open(src, encoding="utf-8").read(), 600)
        label, r = rows[0]
        if not r["ok"]:
            print(src, "FAIL", r["err"], flush=True); continue
        open(out, "w", encoding="utf-8").write("```html\n" + json.loads(r["text"])["code"].strip() + "\n```\n")
        print(src, "->", out, "ok %.0fs" % r["dt"], flush=True)
print("done", flush=True)
