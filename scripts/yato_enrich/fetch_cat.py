#!/usr/bin/env python3
"""fetch_cat.py <out dir>: old YATO / TOYA catalogues (PDF) for the codes that toya24.pl no longer sells. Public files: toya.pl, yato.cz, web archive, two shops through the project proxy. Restartable."""
import os, re, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from curl_cffi import requests
out = sys.argv[1]; T = 'https://toya.pl/download/pobierz/'
D = 'https://toya.pl/en/download/download/'; C = 'https://www.yato.cz/katalogy/'; W = 'https://web.archive.org/web/%sid_/%s'
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
A = re.search(r'(?m)^RPROXY1=.*?(?:://|=["\']?)([^:/@"\'=\s]+:[^@/]+)@', env).group(1); PX = ['http://%s@10.100.0.61:%d' % (A, p) for p in (25608, 25602)]
L = {'yato-2019': ['P https://supply24.online/doc/manual/Mehanicheskie-elementi/Vinti/YATO/Yato-2019.pdf', W % ('2022', 'https://supply24.online/doc/manual/Mehanicheskie-elementi/Vinti/YATO/Yato-2019.pdf')],
     'yato-2022-07': ['P https://vigorus.lt/files/yato_2022_07.pdf', W % ('2023', 'https://vigorus.lt/files/yato_2022_07.pdf')],
     'yato-2024': [C + 'yato-catalogue-2024.pdf', C + 'katalog-yato-2024.pdf', W % ('20240910143418', C + 'yato-catalogue-2024.pdf'), W % ('2024', T + 'katalog-yato-2024')],
     'yato-2025': [C + 'katalog-yato-2025.pdf', W % ('20250916061710', C + 'katalog-yato-2025.pdf'), W % ('2025', T + 'katalog-yato-2025')],
     'toya-2023': [W % ('2023', T + 'katalog-toya-2023-1'), W % ('2023', T + 'katalog-toya-2023')],
     'toya-2024': [C + 'katalog-toya-2024.pdf', W % ('20240910132535', C + 'katalog-toya-2024.pdf')], 'toya-2025': [C + 'katalog-toya-2025.pdf', W % ('20250919172601', C + 'katalog-toya-2025.pdf')],
     'yato-2018': [W % ('20220215005656', 'http://katalog.toya.pl/pdf_kat/KATALOG_YATO_2018.pdf')], 'toya-2024-full': [W % ('20240214230259', 'https://toya.pl/download/filedisplay/katalog-toya-2024')],
     'toya-2025-part': [W % ('20250616060834', 'https://toya.pl/download/filedisplay/katalog-toya-2025')], 'yato-2024-shop': ['https://yatowebshop.hu/yato-katalogus/yato-2024.pdf'],
     'yato-automotive': ['https://www.absoluttools.de/publicfiles/katalogusok/YATO_AUTOMOTIVE.pdf', W % ('2023', 'https://vasasszerszam.hu/publicfiles/katalogusok/YATO_AUTOMOTIVE.pdf')],
     'yato-garden-2009': [W % ('20091015030029', 'http://www.yato.com:80/files/katalogi/YATO_GARDEN_2009_tc77y4nz63.pdf')], 'powerup-2010': [W % ('20100524185901', 'http://www.yato.com:80/files/POWER_UP_2010_katalog_pt9m8uhpts.pdf')],
     'powerup-2015': [W % ('20210924141652', 'https://yato.com/download.php?f=2015/06/POWER_UP_2015_RO_MAIL.pdf')], 'sthor-2010': [W % ('20100524161334', 'http://www.yato.com:80/files/STHOR_FOLDER_hdx4cw8ywy.pdf')],
     'fala-2006': [W % ('20210924155644', 'https://yato.com/download.php?f=2012/03/FALA_katalog_2006_HQ.pdf')], 'fala-2016': [W % ('20161022085818', 'http://www.yato.cz:80/yato-cz/letaky/letak-FALA-2016.pdf')],
     'yato-el-2016': [W % ('20161022092411', 'http://www.yato.cz:80/yato-cz/letaky/letak-yato-el-naradi.pdf')], 'sthor-586-2016': [W % ('20161022085738', 'http://www.yato.cz:80/yato-cz/letaky/TO-586xx-sady-STHOR-ENG.pdf')]}
for n in ('motoryzacyjny-2020', 'elektronarzedzia-i-akcesoria-2020', 'system-18-v-en', 'artykulow-bhp', 'narzedzia-vde-en', 'hydrauliczny-en', 'gastronomiczny-en', 'szafek-serwisowych-en'): L[n] = [D + 'katalog-' + n]
L['garden-petrol'] = [D + 'gasoline-garden-tools-yato']
def one(a):
    n, us = a; p = '%s/%s.pdf' % (out, n); e = []
    if os.path.exists(p): return n, 'have', os.path.getsize(p)
    for u in us:
        for px in (PX if u.startswith('P ') else [None]):
            w = u.replace('P ', ''); c = 0
            for k in range(3 if 'web.archive' in u else 1):
                try:
                    with requests.Session(impersonate='chrome', proxies={'http': px, 'https': px} if px else None) as s, open(p + '.part', 'wb') as f:
                        r = s.get(w, stream=True, timeout=(15, 900)); c = 0
                        if r.status_code in (429, 503) and k < 2: time.sleep(15 * (k + 1)); continue
                        if r.status_code != 200: raise ValueError('HTTP %d' % r.status_code)
                        for b in r.iter_content():
                            if c == 0 and not b.startswith(b'%PDF'): raise ValueError('not a PDF')
                            f.write(b); c += len(b)
                    os.replace(p + '.part', p); return n, 'ok ' + re.sub(r'(//[^/]+).*', r'\1', w), c
                except Exception as x: e.append(re.sub(r'\S*@\S*|\d+\.\d+\.\d+\.\d+\S*', '***', str(x))[:60]); break
    if os.path.exists(p + '.part'): os.remove(p + '.part')
    return n, 'FAIL ' + '; '.join(e), 0
t = time.time()
with ThreadPoolExecutor(6) as ex:
    for f in as_completed([ex.submit(one, x) for x in L.items()]): r = f.result(); print('%4ds %-20s %s %.1f MB' % (time.time() - t, r[0], r[1], r[2] / 1e6), flush=True)
print('DONE')
