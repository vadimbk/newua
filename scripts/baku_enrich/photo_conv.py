#!/usr/bin/env python3
"""photo_conv.py <work dir>: photos_pick.tsv -> jpg (white background, <= 1200 px, q90) in html/image/catalog/product/baku/m/<pid>_<x>.jpg
and photos_final.json pid -> {main, extra: [paths below image/]}. An old main that gives way goes to the gallery. 2 processes."""
import glob, json, os, sys
from multiprocessing import Pool
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]; IMG = H + '/../../html/image/'; OUT = 'catalog/product/baku/m/'
D = json.load(open(W + '/dump_ls_0.json'))
def conv(j):
    if os.path.exists(IMG + j[1]): return 0
    im = Image.open(j[0]).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im)
    im = b.convert('RGB'); im.thumbnail((1200, 1200)); im.save(IMG + j[1], 'JPEG', quality=90, optimize=True); return 1
if __name__ == '__main__':
    os.makedirs(IMG + OUT, exist_ok=True); J, R = [], {}
    for l in open(H + '/photos_pick.tsv'):
        if l[0] == '#': continue
        p, x = l.rstrip('\n').split('\t'); r = R[p] = {'main': '', 'extra': []}
        for i in x.split():
            m = i.startswith('main:'); i = i.replace('main:', ''); dst = '%s%s_%s.jpg' % (OUT, p, i)
            J.append((glob.glob('%s/img/%s/%s.*' % (W, p, i))[0], dst))
            if m: r['main'] = dst; r['extra'].insert(0, D[p]['image'])
            else: r['extra'].append(dst)
    with Pool(2) as P: k = sum(P.map(conv, J))
    json.dump(R, open(W + '/photos_final.json', 'w'), indent=0); print(len(J), 'files,', k, 'converted,', len(R), 'cards')
