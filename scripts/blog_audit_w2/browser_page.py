#!/usr/bin/env python3
"""browser_page.py URL OUT_PREFIX [--wait S] [--js EXPR] - open URL in a NEW tab of the owner's Chromium on VM 111 (tools/browser_panel.py
tunnel/CDP), scroll to load lazy parts, click "View more"-like buttons, save OUT_PREFIX.txt (visible text incl. same-origin
iframes) and OUT_PREFIX.imgs (image URLs), then close the tab. For JS-only pages (AliExpress etc.) that curl_cffi cannot read."""
import sys, time, json
sys.path.insert(0, '/var/www/ls.radio-shop.com.ua/tools')
import browser_panel as bp
url, out = sys.argv[1], sys.argv[2]
wait = float(sys.argv[sys.argv.index('--wait') + 1]) if '--wait' in sys.argv else 12
with bp.Tunnel() as tn:
    bp.ensure_browser(tn)
    tab = tn.http_json('/json/new', method='PUT')
    cdp = bp.CDP(tn, tab['webSocketDebuggerUrl'])
    try:
        cdp.call('Page.navigate', url=url)
        t0 = time.time()
        while time.time() - t0 < 60 and cdp.js('document.readyState') != 'complete':
            time.sleep(1)
        time.sleep(wait)
        for i in range(12):
            cdp.js('window.scrollBy(0, 1200)'); time.sleep(1.2)
        cdp.js('[...document.querySelectorAll("button,a,span,div")].filter(e=>/^(View more|Show more|Посмотреть больше|Показать больше|Більше)$/i.test((e.innerText||"").trim())).slice(0,5).forEach(e=>e.click())')
        time.sleep(3)
        for i in range(8):
            cdp.js('window.scrollBy(0, 1500)'); time.sleep(1.2)
        if '--js' in sys.argv:
            extra = cdp.js(sys.argv[sys.argv.index('--js') + 1]); time.sleep(5)
            print('JS:', json.dumps(extra, ensure_ascii=False)[:3000])
            print('JS2:', json.dumps(cdp.js('[...document.querySelectorAll("a[href],iframe[src],embed[src],object[data]")].map(e=>e.href||e.src||e.data).filter(u=>/pdf|manual|doc|instruction|ae01|alicdn|aliexpress-media.*\\.(pdf|jpg|png)/i.test(u)).slice(-40)'), ensure_ascii=False)[:4000])
        txt = cdp.js('(()=>{let t=document.body.innerText;for(const f of document.querySelectorAll("iframe")){try{t+="\\n\\n[IFRAME]\\n"+f.contentDocument.body.innerText}catch(e){t+="\\n[iframe "+f.src+"]"}}return t})()')
        imgs = cdp.js('(()=>{const s=new Set();const add=d=>d.querySelectorAll("img").forEach(i=>{const u=i.currentSrc||i.src;if(u&&!u.startsWith("data:"))s.add(u)});add(document);for(const f of document.querySelectorAll("iframe")){try{add(f.contentDocument)}catch(e){}}return [...s]})()')
        title = cdp.js('document.title'); final = cdp.js('location.href')
    finally:
        cdp.close()
        try:
            tn.http_json('/json/close/' + tab['id'])
        except Exception:
            pass
open(out + '.txt', 'w').write('URL: %s\nTITLE: %s\n\n%s' % (final, title, txt or ''))
open(out + '.imgs', 'w').write('\n'.join(imgs or []))
print('ok', final, len(txt or ''), 'chars', len(imgs or []), 'images')
