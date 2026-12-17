#!/usr/bin/env python3
"""Translate through Google AI Studio in the VM 111 Chromium (browser_panel transport).

Each input file is one complete prompt (instructions + text to translate). It is sent as is to a new
AI Studio chat; the longest code block of the answer is saved as a fenced ```html block.

Output name: "tr_in_" in the input name becomes "tr_raw_" (tr_in_p1.txt -> tr_raw_p1.txt);
other names get the suffix ".out.txt". Prints one status line per file and "done" at the end.

Usage:
    python3 tools/aistudio_translate.py tr_in_p1.txt tr_in_p2.txt
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import browser_panel as bp

SITE = dict(bp.AISTUDIO)
SITE["answers"] = ('(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();if(!t)return [];'
    'const c=[...t.querySelectorAll("ms-code-block code, pre code")].filter(x=>!x.closest("ms-thought-chunk")).map(x=>x.textContent);'
    # 2026-12-17: the model sometimes returns the HTML as plain answer text without a ```html block;
    # waiting for a code block then never ended. Fall back to the answer text when it starts with a tag.
    'const p=[...t.querySelectorAll("ms-text-chunk")].filter(x=>!x.closest("ms-thought-chunk")).map(x=>x.innerText).join("\\n").trim();'
    'const code=c.sort((a,b)=>b.length-a.length)[0]||(p.startsWith("<")?p:"");'
    'return code?[["model",JSON.stringify({code:code})]]:[]})()')


def out_name(src):
    d, b = os.path.split(src)
    return os.path.join(d, b.replace("tr_in_", "tr_raw_")) if "tr_in_" in b else src + ".out.txt"


def main():
    srcs = sys.argv[1:]
    if not srcs:
        print(__doc__); sys.exit(2)
    bad = 0
    with bp.Tunnel() as t:
        bp.ensure_browser(t)
        for src in srcs:
            rows = bp.run_site(t, SITE, open(src, encoding="utf-8").read(), 600)
            label, r = rows[0]
            if not r["ok"]:
                print(src, "FAIL", r["err"], flush=True); bad += 1; continue
            out = out_name(src)
            with open(out, "w", encoding="utf-8") as fh:
                fh.write("```html\n" + json.loads(r["text"])["code"].strip() + "\n```\n")
            print(src, "->", out, "ok %.0fs" % r["dt"], flush=True)
    print("done", flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
