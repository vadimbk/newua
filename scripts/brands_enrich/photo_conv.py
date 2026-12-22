#!/usr/bin/env python3
"""photo_conv.py: match/photo_pick.tsv (pid, file numbers) -> html/image/catalog/product/brands/<pid>_<n>.jpg
(white background, longest side at most 1000 px, JPEG q88). Existing files are kept."""
import glob, os
from PIL import Image
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'; OUT = '/var/www/ls.radio-shop.com.ua/html/image/catalog/product/brands/'
os.makedirs(OUT, exist_ok=True); n = 0
for l in open(B + 'match/photo_pick.tsv'):
    f = l.split()
    for k in f[1:]:
        dst = OUT + '%s_%s.jpg' % (f[0], k)
        if os.path.exists(dst):
            continue
        src = glob.glob(B + 'img/%s/%s.*' % (f[0], k))[0]
        im = Image.open(src).convert('RGBA'); bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg.convert('RGB')
        im.thumbnail((1000, 1000)); im.save(dst, quality=88); n += 1
print(n, 'written')
