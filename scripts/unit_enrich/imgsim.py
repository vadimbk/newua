"""imgsim.py: is it the same picture? Trims the light background, compares proportions and a 32x32 grey thumbnail (correlation)."""
import json, math, os
from PIL import Image, ImageStat
def sig(f):
    try: im = Image.open(f); im.load()
    except Exception: return None
    w, h = im.size
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b
    g = im.convert('L'); g.thumbnail((600, 600)); m = g.point(lambda v: 255 if v < 215 else 0)
    W, H = m.size; row = list(m.resize((1, H), Image.BOX).getdata()); col = list(m.resize((W, 1), Image.BOX).getdata())
    y = [i for i, v in enumerate(row) if v > 3]; x = [i for i, v in enumerate(col) if v > 3]
    if len(y) < 5 or len(x) < 5: return [w, h, 0, []]
    g = g.crop((x[0], y[0], x[-1] + 1, y[-1] + 1)); r = g.width / g.height; p = list(g.resize((32, 32), Image.BOX).getdata())
    a = sum(p) / 1024; s = math.sqrt(sum((v - a) ** 2 for v in p) / 1024) + 1e-6
    return [w, h, round(r, 4), [round((v - a) / s, 2) for v in p]]
def sim(p, q):
    if not p or not q or not p[3] or not q[3] or abs(math.log(p[2] / q[2])) > .13: return 0
    return sum(a * b for a, b in zip(p[3], q[3])) / 1024
