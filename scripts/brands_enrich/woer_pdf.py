import re, os, glob, urllib.request, urllib.parse, subprocess, time, html
from concurrent.futures import ThreadPoolExecutor
D='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/woer/'
os.makedirs(D+'pdf',exist_ok=True)
UA='Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36'
jobs=[]
for f in sorted(glob.glob(D+'s_*.html')):
    h=open(f,encoding='utf8').read()
    for u in re.findall(r'(/ashx/FileDownload\.ashx\?fileName=([^"\']+))',h):
        jobs.append((f,'https://en.woer.com'+html.unescape(u[0]), D+'pdf/'+os.path.basename(f)[2:-5]+'__'+os.path.basename(u[1])))
def dl(j):
    f,url,loc=j
    if not os.path.exists(loc) or os.path.getsize(loc)<500:
        try: open(loc,'wb').write(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=60).read()); time.sleep(0.3)
        except Exception as e: return loc,'ERR '+str(e)
    ok=open(loc,'rb').read(5)==b'%PDF-'
    if ok: subprocess.run(['pdftotext','-layout',loc,loc[:-4]+'.txt'])
    return loc,ok
with ThreadPoolExecutor(4) as ex:
    for loc,ok in ex.map(dl,jobs): print(os.path.basename(loc),ok)
