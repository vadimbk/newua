#!/usr/bin/env python3
"""Open a staging page in the VM Chromium and screenshot the article block.
Usage: shot_page.py <url> <out.png> <width> [max_height]"""
import sys, time, base64
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp
url, out, width = sys.argv[1], sys.argv[2], int(sys.argv[3]); maxh = int(sys.argv[4]) if len(sys.argv) > 4 else 6000
with bp.Tunnel() as t:
    bp.ensure_browser(t)
    tab = t.http_json("/json/new", method="PUT"); cdp = bp.CDP(t, tab["webSocketDebuggerUrl"])
    try:
        cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=width < 600)
        cdp.call("Page.enable"); cdp.call("Page.navigate", url=url); time.sleep(8)
        cdp.js("window.scrollTo(0, document.body.scrollHeight)"); time.sleep(3); cdp.js("window.scrollTo(0,0)"); time.sleep(1)
        r = cdp.js('(()=>{const e=document.querySelector(".us-blog-post-text, .blog-article-description, .oct-blog-description, article, #content")||document.body;const b=e.getBoundingClientRect();return {x:b.left+scrollX,y:b.top+scrollY,w:b.width,h:b.height,sel:e.className||e.id}})()')
        h = min(r["h"], maxh)
        shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=True, clip={"x": r["x"], "y": r["y"], "width": r["w"], "height": h, "scale": 1})
        open(out, "wb").write(base64.b64decode(shot["data"])); print("saved", out, r)
    finally:
        cdp.close()
        try: t.http_json("/json/close/" + tab["id"])
        except Exception: pass
