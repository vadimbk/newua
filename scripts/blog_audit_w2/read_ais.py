"""Read-only rescue: read the last AI Studio model answer from the open tab (no navigation, no input).
Usage: python3 read_ais.py <out_file>. Prints done flag, url tail and answer length; saves the code block (or text) to out_file."""
import sys, json
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp

JS = ('(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();if(!t)return null;'
      'const code=[...t.querySelectorAll("ms-code-block")].filter(c=>!c.closest("ms-thought-chunk")).map(c=>{const p=c.querySelector("pre, code");return (p||c).innerText});'
      'const txt=[...t.querySelectorAll("ms-text-chunk")].filter(c=>!c.closest("ms-thought-chunk")).map(c=>c.innerText.trim()).join("\\n\\n");'
      'return JSON.stringify({url:location.href.slice(-60),turns:document.querySelectorAll(".chat-turn-container").length,'
      'done:!!t.querySelector(".model-run-time-pill, .turn-action-strip-meta"),code:code,txt:txt})})()')

with bp.Tunnel() as tunnel:
    tab = [t for t in tunnel.http_json("/json/list") if t.get("type") == "page" and "aistudio.google.com" in t.get("url", "")][0]
    cdp = bp.CDP(tunnel, tab["webSocketDebuggerUrl"])
    r = cdp.js(JS)
    cdp.close()
if not r:
    print("no model turn"); sys.exit(1)
d = json.loads(r)
body = max(d["code"], key=len) if d["code"] else d["txt"]
open(sys.argv[1], "w", encoding="utf-8").write(body.rstrip("\n") + "\n")
print("done=%s turns=%s url=...%s code_blocks=%d len=%d txt_len=%d" % (d["done"], d["turns"], d["url"], len(d["code"]), len(body), len(d["txt"])))
