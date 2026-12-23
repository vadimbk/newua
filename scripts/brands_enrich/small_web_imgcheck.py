"""Keep only image URLs that answer with an image; results cached in src/img_check.json."""
import json, os, time
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
CACHE = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/small_web_img_check.json'


def check(u):
    st = False
    for i in range(3):
        try:
            r = requests.get(u, impersonate='chrome', timeout=40, stream=True)
            code, ct = r.status_code, r.headers.get('content-type', '')
            r.close()
            st = code == 200 and ct.startswith('image')
            if code != 429:
                break
        except Exception:
            st = None
        time.sleep(5)
    return st


def alive(urls):
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    todo = [u for u in urls if u not in cache]
    with ThreadPoolExecutor(3) as ex:
        for u, ok in zip(todo, ex.map(check, todo)):
            if ok is not None:
                cache[u] = ok
    json.dump(cache, open(CACHE, 'w'))
    return [u for u in urls if cache.get(u)]
