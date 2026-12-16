#!/usr/bin/env python3
"""Generate images with Grok (x.com/i/grok tab on VM, via browser_panel CDP). Usage: grok_images.py <name> <prompt_file>
Saves every generated image of the answer as gen/<name>_<n>.<ext>."""
import sys, json, base64, time, os
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp

name, prompt = sys.argv[1], open(sys.argv[2], encoding="utf-8").read().strip()
SITE = dict(bp.GROK)
SITE["name"] = "GROKIMG"
SITE["empty_ok"] = False
SITE["answers"] = ('(()=>{const g=[...document.querySelectorAll("div.group.items-start")].pop();if(!g)return [];'
                   'const imgs=[...g.querySelectorAll("img")].filter(i=>i.naturalWidth>=256).map(i=>i.currentSrc||i.src);'
                   'const u=[...new Set(imgs)];return u.length?[["grok",JSON.stringify(u)]]:[]})()')
with bp.Tunnel() as t:
    bp.ensure_browser(t)
    rows = bp.run_site(t, SITE, prompt, 420)
    label, r = rows[0]
    if not r["ok"]:
        print("FAIL", r["err"]); sys.exit(1)
    urls = json.loads(r["text"])
    print("images:", len(urls), "%.0fs" % r["dt"])
    tab = bp.find_or_open_tab(t, SITE)
    cdp = bp.CDP(t, tab["webSocketDebuggerUrl"])
    try:
        for n, u in enumerate(urls, 1):
            js = ('(async()=>{const r=await fetch(%s,{credentials:"include"});const b=await r.blob();'
                  'return await new Promise(res=>{const f=new FileReader();f.onload=()=>res(f.result);f.readAsDataURL(b)})})()' % json.dumps(u))
            data = cdp.js(js)
            head, b64 = data.split(",", 1)
            ext = {"image/png": "png", "image/webp": "webp"}.get(head.split(";")[0][5:], "jpg")
            fn = "gen/%s_%d.%s" % (name, n, ext)
            open(fn, "wb").write(base64.b64decode(b64))
            print("saved", fn, os.path.getsize(fn))
    finally:
        cdp.close()
