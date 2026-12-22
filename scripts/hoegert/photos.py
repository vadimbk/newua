#!/usr/bin/env python3
"""photos.py <work dir> <site root> [--ids=pid,..] [--sheet]: photos of HOEGERT cards -> <work dir>/build/photos.json pid -> {main, gallery: [path below image/]}
and the files under <site root>/image/catalog/product/hoegert/.
  main: the present main picture in its eopt 1800x1800 version (the feed gives 800x800); a card without a photo takes the first maker photo
  gallery: the other eopt gallery pictures, then the maker photos (hoegert.com, else shop.hoegert.com) that are not the same picture as one taken
  already (imgsim: trimmed 32x32 thumbnails), without warranty banners, nearly blank pictures and pictures under 400 px. PNG becomes JPEG on white, at most 1800 px.
eopt pictures are loaded through the RPROXY* exits of .env and directly, several threads each. --sheet draws contact sheets build/sheet_NN.jpg."""
import xml.etree.ElementTree as ET
import collections, hashlib, html, io, json, os, queue, re, sys, threading, time
import requests
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../unit_enrich'))
import imgsim
W, ROOT = sys.argv[1], sys.argv[2]; OPT = {a[2:].split('=')[0]: a.split('=', 1)[1] if '=' in a else '1' for a in sys.argv[3:] if a[:2] == '--'}
REL = 'catalog/product/hoegert/'; DST = ROOT + '/image/' + REL; os.makedirs(DST, exist_ok=True); os.makedirs(W + '/eopt_img', exist_ok=True)
D = json.load(open(W + '/dump_ls_1.json')); M = json.load(open(W + '/maker/match.json')); O = json.load(open(W + '/maker/maker.json')); E = json.load(open(W + '/eopt.json')); S = json.load(open(W + '/shop.json'))
OID = {o['id']: k for k, o in O.items()}; IDS = OPT['ids'].split(',') if 'ids' in OPT else sorted(D, key=int)
ENV = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env')).read(); PX = [m[2].strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', ENV, re.M)]
mname = lambda u: W + '/maker/img/' + re.sub(r'[^\w.-]', '_', '_'.join(u.split('/')[-3:]))
sname = lambda u: W + '/maker/img/shop_' + re.sub(r'[^\w.-]', '_', u.rsplit('/', 1)[1])
ename = lambda f: W + '/eopt_img/' + f
# an EAN the feed gives to several articles: pictures of the other articles' eopt pages that are not on the card's own page are
# foreign (the old supplier import took the first offer of the EAN); they leave the old gallery, a foreign main is replaced (2026-12-22)
FEED = collections.defaultdict(list)
for o in ET.parse(W + '/eopt_feed.xml').getroot().iter('offer'):
    FEED[(o.findtext('sku') or '').strip()].append(((o.findtext('code') or '').strip().upper(), (o.findtext('url') or '').strip().rsplit('/', 1)[-1], o.findtext('picture') or o.findtext('image') or ''))
imgid = lambda p: (re.search(r'(\d{9}_\d+)', p or '') or [None, None])[1]
def page_ids(slug):
    e = E.get(slug) or {}; return {imgid(f) for f in (e.get('ru', {}).get('images') or e.get('uk', {}).get('images') or [])}
norm = lambda s: re.sub(r'[^A-Z0-9]', '', (s or '').upper().translate(str.maketrans('АВСЕНКМОРТХ', 'ABCEHKMOPTX')))
def alien(c):
    e = re.search(r'BOC-(\d{8,14})', D[c]['upc']); offers = FEED.get(e[1], []) if e else []
    if len({norm(k) for k, _, _ in offers}) < 2: return set()
    a = norm(M[c]['art'])
    if not any(norm(k) == a for k, _, _ in offers): return set()   # the card's own offer is not found: nothing is called foreign
    own = (page_ids(M[c]['eopt'].rsplit('/', 1)[-1]) if M[c]['eopt'] else set()) | {imgid(i) for k, _, i in offers if norm(k) == a}
    return set().union(*[page_ids(u) | {imgid(i)} for k, u, i in offers if norm(k) != a]) - own - {None}   # pages and feed pictures
pid_of = lambda p: re.sub(r'(?:-\d+x\d+)?\.\w+$', '', os.path.basename(html.unescape(p or '')))     # 000742786_1-800x800.jpg -> 000742786_1


def fetch(files):
    """eopt files/products/<file> into eopt_img/, threads per proxy and direct"""
    q = queue.Queue(); [q.put((f, 0)) for f in files if not os.path.exists(ename(f))]; st = collections.Counter()
    def run(px):
        s = requests.Session(); s.headers['User-Agent'] = 'Mozilla/5.0'
        if px: s.proxies = {'http': px, 'https': px}
        while True:
            try: f, k = q.get_nowait()
            except queue.Empty: return
            try:
                r = s.get('https://eopt.ua/files/products/' + f, timeout=60)
                if r.status_code == 200 and r.content[:3] in (b'\xff\xd8\xff', b'\x89PN', b'RIF', b'GIF'): open(ename(f) + '.part', 'wb').write(r.content); os.replace(ename(f) + '.part', ename(f)); st['ok'] += 1
                elif r.status_code == 404: st['404'] += 1
                else: raise RuntimeError(r.status_code)
            except Exception:
                st['err'] += 1; time.sleep(3)
                if k < 4: q.put((f, k + 1))
    T = [threading.Thread(target=run, args=(p,)) for p in [None] * 4 + PX * 3]; [t.start() for t in T]; [t.join() for t in T]; return dict(st)


def put(src, tag):
    """copy a picture into the site as JPEG (PNG on white), at most 1800 px; returns the path below image/ or None"""
    try: im = Image.open(src); im.load()
    except Exception: return None
    if min(im.size) < 400: return None
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b
    im = im.convert('RGB'); im.thumbnail((1800, 1800))
    g = im.convert('L').resize((200, 200)); h = g.histogram()
    if sum(h[:235]) / sum(h) < 0.01: return None          # a nearly blank picture (transparent PNG without the product)
    name = re.sub(r'[^\w-]', '_', tag)[:80] + '_' + hashlib.md5(open(src, 'rb').read()).hexdigest()[:8] + '.jpg'
    if not os.path.exists(DST + name): im.save(DST + name + '.part', 'JPEG', quality=88, optimize=True); os.replace(DST + name + '.part', DST + name)
    return REL + name


def main():
    plan = {}
    for c in IDS:
        m = M[c]; e = E.get(m['eopt'].rsplit('/', 1)[-1]) if m['eopt'] else None; ef = (e or {}).get('ru', {}).get('images') or (e or {}).get('uk', {}).get('images') or []
        o = O.get(OID[m['maker'][0]]) if m['maker'] and m['maker'][0] in OID else None
        mk = [mname(u) for u in o['images']] if o else [sname(u) for u in S.get(m['art'], {}).get('images', [])]
        plan[c] = dict(cur=D[c]['image'], cur_gal=D[c]['images'], eopt=ef, maker=[f for f in mk if os.path.exists(f) and not re.search(r'(?i)garan|gwaranc|warrant', f)])
    print('eopt pictures:', fetch(sorted({f for p in plan.values() for f in p['eopt']})))
    out, st = {}, collections.Counter()
    for c, p in plan.items():
        al = alien(c)
        if imgid(p['cur']) in al: st['foreign main replaced'] += 1; p['cur'] = ''
        cur = pid_of(p['cur']); ef = [f for f in p['eopt'] if os.path.exists(ename(f))]
        main_f = next((f for f in ef if f.startswith(cur + '.')), None)
        main = put(ename(main_f), 'eopt_' + cur) if main_f else None
        if main: st['main 1800'] += 1
        elif not p['cur'] and (ef or p['maker']): main = put(ename(ef[0]) if ef else p['maker'][0], 'main_' + M[c]['art']); st['main new'] += bool(main)
        taken = [ROOT + '/image/' + x for x in [main or html.unescape(p['cur'])] if x]; gal = []
        sig = [imgsim.sig(f) for f in taken]
        for f in [ename(x) for x in ef if x != main_f] + p['maker']:
            g = imgsim.sig(f)
            if not g or any(imgsim.sim(g, h) > 0.92 for h in sig if h): st['same picture'] += 1; continue
            r = put(f, ('eopt_' if '/eopt_img/' in f else 'hoegert_') + os.path.splitext(os.path.basename(f))[0][:40])
            if r: gal.append(r); sig.append(g)
        # old gallery rows: kept unless the same picture is in the new set
        st['foreign old gallery dropped'] += sum(imgid(x) in al for x in p['cur_gal'])
        keep = [x for x in p['cur_gal'] if imgid(x) not in al and os.path.exists(ROOT + '/image/' + html.unescape(x)) and not any(imgsim.sim(imgsim.sig(ROOT + '/image/' + html.unescape(x)), h) > 0.92 for h in sig if h)]
        st['old gallery kept'] += len(keep); st['gallery'] += len(gal)
        out[c] = dict(main=main or '', gallery=[html.unescape(x) for x in keep] + gal)
    json.dump(out, open(W + '/build/photos.json', 'w'), ensure_ascii=False, indent=0); print(len(out), 'cards', dict(st))
    if 'sheet' in OPT: sheets(out)


def sheets(out):
    from PIL import ImageDraw, ImageFont
    FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13); T = 150; ids = list(out)
    for k in range(0, len(ids), 8):
        part = ids[k:k + 8]; rows = []
        for c in part:
            r = [('grey', ROOT + '/image/' + html.unescape(x)) for x in [D[c]['image']] + D[c]['images'] if x]
            r += [('red', ROOT + '/image/' + out[c]['main'])] * bool(out[c]['main']) + [('green', ROOT + '/image/' + x) for x in out[c]['gallery']]; rows.append((c, r))
        im = Image.new('RGB', (min(14, max(len(r) for _, r in rows)) * (T + 8) + 8, len(part) * (T + 28)), 'white'); d = ImageDraw.Draw(im)
        for y, (c, r) in enumerate(rows):
            d.text((4, y * (T + 28) + 3), '%s %s | %s' % (c, M[c]['art'], html.unescape(D[c]['name'].get('2', ''))[:110]), fill='black', font=FT)
            for x, (col, f) in enumerate(r[:14]):
                try: t = Image.open(f).convert('RGB'); t.thumbnail((T, T))
                except Exception: t = Image.new('RGB', (T, T), 'pink')
                X, Y = 4 + x * (T + 8), y * (T + 28) + 21; im.paste(t, (X + 2, Y + 2)); d.rectangle((X, Y, X + T + 3, Y + T + 3), outline=col, width=3)
        im.save(W + '/build/sheet_%02d.jpg' % (k // 8 + 1), quality=80)


main()
