#!/usr/bin/env python3
"""Send one prompt file to the AI Studio tab only; print the answer."""
import sys
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp
prompt = open(sys.argv[1], encoding="utf-8").read()
with bp.Tunnel() as t:
    bp.ensure_browser(t)
    for label, r in bp.run_site(t, bp.AISTUDIO, prompt, 600):
        print("[%s] %.0fs" % (label, r["dt"])); print(r["text"] if r["ok"] else "FAIL " + r["err"])
