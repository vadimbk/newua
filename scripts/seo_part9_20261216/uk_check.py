#!/usr/bin/env python3
"""Send each UK text to AI Studio for a 2019-orthography / russism check.
Saves the corrected text (from the code block) to uk_checked/<name> and the list of edits to out/ukcheck_<name>.txt."""
import sys, os, json
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp
SITE = dict(bp.AISTUDIO)
SITE["answers"] = ('(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();if(!t)return [];'
    'const c=[...t.querySelectorAll("ms-code-block code, pre code")].filter(x=>!x.closest("ms-thought-chunk")).map(x=>x.textContent);'
    'const p=[...t.querySelectorAll("ms-text-chunk")].filter(x=>!x.closest("ms-thought-chunk")).map(x=>x.innerText).join("\\n");'
    'const code=c.sort((a,b)=>b.length-a.length)[0]||"";'
    'return code?[["model",JSON.stringify({code:code,text:p})]]:[]})()')
head = open("out/uk_check_prompt_head.txt", encoding="utf-8").read()
with bp.Tunnel() as t:
    bp.ensure_browser(t)
    for src in sys.argv[1:]:
        name = os.path.basename(src)
        rows = bp.run_site(t, SITE, head + "\n\n" + open(src, encoding="utf-8").read(), 600)
        label, r = rows[0]
        if not r["ok"]:
            print(name, "FAIL", r["err"]); continue
        d = json.loads(r["text"])
        open("uk_checked/" + name, "w", encoding="utf-8").write(d["code"].strip() + "\n")
        open("out/ukcheck_" + name + ".txt", "w", encoding="utf-8").write(d["text"])
        print(name, "ok %.0fs" % r["dt"], flush=True)
