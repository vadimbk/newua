#!/usr/bin/env python3
"""fetch_gi.py <match.json> <out dir> [threads per route] [limit]
grandinstrument.ua product pages of the matched GI cards, both languages (uk = /ua/<slug>/, ru = /<slug>/ with the ru locale cookie).
When a page has "show all" buttons, the full characteristics (onShowChars) and the full kit (onShowSets) are fetched through the
site's own OctoberCMS AJAX handlers. Routes: direct + PROXY* and RPROXY* of the project .env (values never printed); GI_ROUTES=direct,RPROXY_UA picks some.
Output: <out>/<lang>_<slug>.html.gz, <lang>_<slug>.chars.json.gz, <lang>_<slug>.sets.json.gz. Restartable: done files are skipped."""
import gzip, json, os, queue, re, sys, threading, time, collections
from curl_cffi import requests as cr

match, out = sys.argv[1], sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 2
lim = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
os.makedirs(out, exist_ok=True)
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
routes = {'direct': None}
routes.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^((?:R?PROXY)\w*)=(.+)$', env, re.M)})
if os.environ.get('GI_ROUTES'):  # the site answers 403 to non-UA exits (RPROXY1/3, PROXYUS*, PROXYPL), 2026-12-22
    routes = {k: v for k, v in routes.items() if k in os.environ['GI_ROUTES'].split(',')}
BASE = 'https://grandinstrument.ua'

slugs = sorted({s for v in json.load(open(match))['hit'].values() for s in v['slugs']})
jobs = [(lang, s) for s in slugs for lang in ('uk', 'ru') if not os.path.exists(os.path.join(out, '%s_%s.html.gz' % (lang, s)))][:lim]
q = queue.Queue(); [q.put((j, 0)) for j in jobs]
stat = collections.Counter(); bad = collections.Counter(); lock = threading.Lock(); t0 = time.time(); done = [0]


def url(lang, slug):
    return '%s/%s%s/' % (BASE, 'ua/' if lang == 'uk' else '', slug)


def save(path, data):
    tmp = path + '.part'
    with gzip.open(tmp, 'wt', encoding='utf-8') as f:
        f.write(data)
    os.replace(tmp, path)


def session(route, lang):
    s = cr.Session(impersonate='chrome', timeout=40)
    if routes[route]:
        s.proxies = {'http': routes[route], 'https': routes[route]}
    if lang == 'ru':
        s.post(BASE + '/ua/', data={'locale': 'ru'}, headers={'X-OCTOBER-REQUEST-HANDLER': 'onSwitchLocale', 'X-Requested-With': 'XMLHttpRequest'})
    return s


def ajax(s, u, handler, data):
    r = s.post(u, data=data, headers={'X-OCTOBER-REQUEST-HANDLER': handler, 'X-Requested-With': 'XMLHttpRequest',
                                      'Referer': u})
    if r.status_code != 200:
        raise RuntimeError('%s %d' % (handler, r.status_code))
    json.loads(r.text)
    return r.text


def work(route, lang_pref):
    sess = {}
    while bad[route] < 8:
        try:
            (lang, slug), n = q.get_nowait()
        except queue.Empty:
            return
        try:
            if lang not in sess:
                sess[lang] = session(route, lang)
            s = sess[lang]; u = url(lang, slug)
            r = s.get(u, headers={'Referer': BASE + '/'}, allow_redirects=False)
            if lang == 'ru' and r.status_code in (301, 302) and '/ua/' in r.headers.get('location', ''):
                sess.pop(lang, None)  # the ru locale of the session was lost: new session, try again
                raise RuntimeError('ru locale lost')
            if r.status_code in (301, 302, 404, 410):
                with lock:
                    stat['%s http%d' % (lang, r.status_code)] += 1
                save(os.path.join(out, '%s_%s.html.gz' % (lang, slug)), '<!-- HTTP %d %s -->' % (r.status_code, r.headers.get('location', '')))
                continue
            if r.status_code != 200:
                raise RuntimeError('get %d' % r.status_code)
            h = r.text
            is_ru = 'цена в интернет-магазине' in h or 'Характеристики и комплектация' in h
            if (lang == 'ru') != is_ru and 'Характеристик' in h:
                sess.pop(lang, None)
                raise RuntimeError('wrong language')
            base = os.path.join(out, '%s_%s' % (lang, slug))
            if 'chars-show' in h:
                save(base + '.chars.json.gz', ajax(s, u, 'onShowChars', {'chars_all': 'true'}))
            if 'sets-show' in h:
                save(base + '.sets.json.gz', ajax(s, u, 'onShowSets', {'sets_all': 'true'}))
            save(base + '.html.gz', h)
            with lock:
                stat[route + ' ok'] += 1; bad[route] = 0; done[0] += 1
                if done[0] % 500 == 0:
                    print(done[0], 'pages', round(time.time() - t0), 's', dict(stat), flush=True)
        except Exception as e:
            with lock:
                stat['%s err %s' % (route, str(e)[:40])] += 1; bad[route] += 1
            if n < 4:
                q.put(((lang, slug), n + 1))
            else:
                print('failed', lang, slug, e, flush=True)
            time.sleep(5)
        time.sleep(0.4)


th = [threading.Thread(target=work, args=(r, None)) for r in routes for _ in range(per)]
[t.start() for t in th]; [t.join() for t in th]
print(len(jobs), 'jobs,', done[0], 'pages, left', q.qsize(), 'in', round(time.time() - t0), 's', dict(stat), flush=True)
