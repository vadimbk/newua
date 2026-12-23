#!/usr/bin/env python3
"""Get Cloudflare clearance cookies of a site from Chromium on the VM (tools/browser_panel.py access path).

Opens its own tab with the URL, waits until the challenge page is gone, saves cookies + the browser
User-Agent to <out.json>, closes the tab. Other tabs are not touched.

Usage: python3 cf_cookie.py <url> <out.json> [wait seconds, default 60]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tools'))
import browser_panel as bp  # noqa: E402


def main():
    url, out = sys.argv[1], sys.argv[2]
    wait = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    with bp.Tunnel() as tun:
        bp.ensure_browser(tun)
        tab = tun.http_json('/json/new?' + url, method='PUT')
        try:
            cdp = bp.CDP(tun, tab['webSocketDebuggerUrl'])
            t0 = time.time()
            title = ''
            while time.time() - t0 < wait:
                time.sleep(3)
                try:
                    title = cdp.js('document.title') or ''
                    ready = cdp.js('document.readyState')
                except Exception:
                    continue
                low = title.lower()
                if ready == 'complete' and 'just a moment' not in low and 'attention required' not in low \
                        and 'momento' not in low and title:
                    break
            ua = cdp.js('navigator.userAgent')
            cookies = cdp.call('Network.getCookies', urls=[url]).get('cookies', [])
            html = cdp.js('document.documentElement.outerHTML') or ''
            cdp.close()
            json.dump({'url': url, 'title': title, 'ua': ua, 'cookies': cookies, 'html_len': len(html)},
                      open(out, 'w'), ensure_ascii=False, indent=1)
            open(out + '.html', 'w').write(html)
        finally:
            try:
                tun.http_json('/json/close/' + tab['id'])
            except ValueError:
                pass  # the endpoint answers plain text "Target is closing"
    print('title:', title[:80], '| cookies:', [c['name'] for c in cookies], '| html', len(html))


if __name__ == '__main__':
    main()
