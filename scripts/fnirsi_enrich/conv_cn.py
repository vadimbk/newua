#!/usr/bin/env python3
"""conv_cn.py <src> <dst>: fnirsi.cn picture -> JPEG on white. Product shots (small object on a big white canvas) are trimmed to the
object and put on a square canvas with a 6% margin; photos without a white field stay as they are. Longest side <= 1500."""
import sys
from PIL import Image, ImageChops
im = Image.open(sys.argv[1]).convert('RGBA'); bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg.convert('RGB')
box = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).convert('L').point(lambda v: 255 if v > 12 else 0).getbbox()
if box and (box[2] - box[0]) * (box[3] - box[1]) < 0.8 * im.width * im.height:
    o = im.crop(box); s = int(max(o.size) * 1.12); c = Image.new('RGB', (s, s), 'white'); c.paste(o, ((s - o.width) // 2, (s - o.height) // 2)); im = c
im.thumbnail((1500, 1500)); im.save(sys.argv[2], 'JPEG', quality=88, optimize=True); print(sys.argv[2], im.size)
