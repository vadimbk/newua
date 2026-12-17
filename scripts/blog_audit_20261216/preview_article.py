#!/usr/bin/env python3
"""Render a blog article description (as stored on staging) with the theme CSS in the VM Chromium and screenshot it.
Local /image/ files are inlined as data URIs because the VM cannot reach staging.
Usage: preview_article.py <html_file> <out.png> <width> [max_height]"""
import sys, re, os, base64, time, urllib.parse
sys.path.insert(0, "/var/www/ls.radio-shop.com.ua/tools")
import browser_panel as bp
src, out, width = sys.argv[1], sys.argv[2], int(sys.argv[3]); maxh = int(sys.argv[4]) if len(sys.argv) > 4 else 8000
root = "/var/www/ls.radio-shop.com.ua/html/catalog/view/theme/oct_ultrastore/stylesheet/"
img_root = "/var/www/ls.radio-shop.com.ua/html/image/"
def read_css(name):
    t = open(root + name, encoding="utf-8", errors="replace").read()
    def font(m):
        p = os.path.normpath(os.path.join(root, m.group(1).split("?")[0].split("#")[0]))
        if not os.path.isfile(p) or not p.endswith((".woff2", ".woff", ".ttf")): return "url()"
        mime = {"woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf"}[p.rsplit(".", 1)[1]]
        return "url(data:%s;base64,%s)" % (mime, base64.b64encode(open(p, "rb").read()).decode())
    return re.sub(r"url\(['\"]?([^'\")]+)['\"]?\)", font, t)
def inline(m):
    p = img_root + urllib.parse.unquote(m.group(1).split("?")[0])
    if not os.path.isfile(p): return 'src="missing"'
    ext = p.rsplit(".", 1)[1].lower(); mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "gif": "gif", "webp": "webp"}.get(ext, "jpeg")
    return 'src="data:image/%s;base64,%s"' % (mime, base64.b64encode(open(p, "rb").read()).decode())
css = "".join("<style>%s</style>" % read_css(n) for n in ["bootstrap.min.css", "fonts.css", "main.css", "responsive.css", "dynamic_stylesheet.css"])
body = re.sub(r'src="/image/([^"]+)"', inline, open(src, encoding="utf-8").read())
body = body.replace('<div class="art-products"></div>', '<div style="border:2px dashed #71be00;padding:14px;color:#71be00;text-align:center;margin:16px 0">[product block]</div>')
page = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">%s</head>'
        '<body style="background:#fff"><div class="container" style="padding:20px 0"><div class="us-blog-post-text" id="pv">%s</div></div></body></html>') % (css, body)
with bp.Tunnel() as t:
    bp.ensure_browser(t)
    tab = t.http_json("/json/new", method="PUT"); cdp = bp.CDP(t, tab["webSocketDebuggerUrl"])
    try:
        cdp.call("Emulation.setDeviceMetricsOverride", width=width, height=1000, deviceScaleFactor=1, mobile=width < 600)
        cdp.call("Page.enable")
        fr = cdp.call("Page.getFrameTree")["frameTree"]["frame"]["id"]
        cdp.call("Page.setDocumentContent", frameId=fr, html=page)
        time.sleep(4)
        r = cdp.js('(()=>{const b=document.querySelector("#pv").getBoundingClientRect();return {x:b.left+scrollX,y:b.top+scrollY,w:b.width,h:b.height}})()')
        shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=True,
                        clip={"x": r["x"], "y": r["y"], "width": r["w"], "height": min(r["h"], maxh), "scale": 1})
        open(out, "wb").write(base64.b64decode(shot["data"])); print("saved", out, {k: round(v) for k, v in r.items()})
    finally:
        cdp.close()
        try: t.http_json("/json/close/" + tab["id"])
        except Exception: pass
