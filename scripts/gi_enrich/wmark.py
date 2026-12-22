#!/usr/bin/env python3
"""wmark.py: has a grandinstrument.ua photo the shop watermark (round red-green logo + green "ИНТЕРНЕТ-МАГАЗИН" bar, bottom left)?
Checked on contact sheets 2026-12-22. Usage as a module: wmark(path) -> bool; as a script: wmark.py <files...> prints the hits."""
import sys
from PIL import Image


def wmark(path):
    """red logo core (compact cluster) + green logo ring / bar in the bottom-left quarter; positions differ between uploads"""
    try:
        im = Image.open(path).convert('RGB').resize((500, 500))
    except Exception:
        return False
    px = im.load()
    red = [(x, y) for x in range(0, 260) for y in range(330, 500) if px[x, y][0] > 170 and px[x, y][1] < 90 and px[x, y][2] < 90]
    grn = [(x, y) for x in range(0, 260) for y in range(330, 500) if px[x, y][1] > 120 and px[x, y][0] < 110 and px[x, y][2] < 120]
    if len(grn) < 120:
        return False
    gx0 = min(a for a, b in grn); gy0 = min(b for a, b in grn); gy1 = max(b for a, b in grn)
    core = [(x, y) for x, y in red if gx0 <= x <= gx0 + 70 and gy0 - 30 <= y <= gy1]       # red core of the round logo, next to its green ring
    if len(core) < 30:
        return False
    w = max(a for a, b in core) - min(a for a, b in core); h = max(b for a, b in core) - min(b for a, b in core)
    return w <= 30 and h <= 30


if __name__ == '__main__':
    for f in sys.argv[1:]:
        if wmark(f):
            print(f)
