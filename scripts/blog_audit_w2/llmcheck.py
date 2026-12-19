#!/usr/bin/env python3
"""Send a prompt built from text files to the browser panel (AI Studio, ChatGPT, Grok); save answers."""
import sys, os, time
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp

out, files = sys.argv[1], sys.argv[2:]
head = open(os.path.join(os.path.dirname(__file__), "prompt_check.txt"), encoding="utf-8").read()
body = "\n\n".join("===== TEXT: %s =====\n%s" % (os.path.basename(f), open(f, encoding="utf-8").read()) for f in files)
prompt = head + "\n\n" + body
t = time.time()
rows = bp.run(prompt, timeout=600)
with open(out, "w", encoding="utf-8") as fh:
    for label, r in rows:
        fh.write("=" * 80 + "\n[%s] %.1fs\n" % (label, r["dt"]))
        fh.write((r["text"] if r["ok"] else "FAIL: " + r["err"]) + "\n")
print("done", out, "%.0fs" % (time.time() - t), len(prompt), "chars")
