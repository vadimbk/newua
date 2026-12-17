#!/usr/bin/env python3
"""spark_image.py - generate images with FLUX.2 klein 9B (ComfyUI on the DGX Spark) via Open WebUI.

Free, runs on the owner's hardware. ~5 s per 1024x1024 image (4 steps).
Config from project-root .env: OWUI_BASE_URL, OWUI_API_KEY.

Usage:
  python3 tools/spark_image.py "product photo of a yellow multimeter, white background" -o out.png
  python3 tools/spark_image.py "prompt" -n 3 -o banner.png          # banner_1.png .. banner_3.png
  python3 tools/spark_image.py "prompt" --size 1344x768 -o wide.png
  python3 tools/spark_image.py -f prompt.txt -o out.png
  python3 tools/spark_image.py --health

Prompts work best in English. A short large headline in quotes renders well (Latin and Cyrillic);
small text and device labels come out garbled.

(c) 2026 WebFlyer.us + Claude AI (CLD) - dev tooling, not shipped to the storefront.
"""
import argparse
import pathlib
import re
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_env():
    env = {}
    try:
        for line in (ROOT / ".env").read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    except OSError as e:
        sys.exit(f"spark_image: cannot read {ROOT / '.env'}: {e.strerror}")
    for k in ("OWUI_BASE_URL", "OWUI_API_KEY"):
        if not env.get(k):
            sys.exit(f"spark_image: {k} missing in .env")
    return env["OWUI_BASE_URL"].rstrip("/"), env["OWUI_API_KEY"]


def out_paths(out, n):
    p = pathlib.Path(out)
    if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        p = p.with_suffix(".png")
    return [p] if n == 1 else [p.with_name(f"{p.stem}_{i}{p.suffix}") for i in range(1, n + 1)]


def main():
    ap = argparse.ArgumentParser(description="Generate images on the Spark (FLUX.2 klein via Open WebUI)")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("-f", "--file", help="read the prompt from a file")
    ap.add_argument("-o", "--out", default="spark_image.png")
    ap.add_argument("-n", type=int, default=1, help="number of images (1-8)")
    ap.add_argument("--size", help="WIDTHxHEIGHT, e.g. 1344x768 (default 1024x1024)")
    ap.add_argument("--health", action="store_true")
    a = ap.parse_args()
    base, key = load_env()
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {key}"})

    if a.health:
        r = s.get(base + "/api/v1/images/models", timeout=15)
        r.raise_for_status()
        print("ok", base, [m.get("id") for m in r.json()])
        return
    prompt = pathlib.Path(a.file).read_text().strip() if a.file else (a.prompt or "")
    if not prompt:
        ap.error("prompt is required")
    if not 1 <= a.n <= 8:
        ap.error("-n must be 1..8")
    if a.size and not re.fullmatch(r"\d{3,4}x\d{3,4}", a.size):
        ap.error("--size must look like 1344x768")

    paths = out_paths(a.out, a.n)
    t0 = time.time()
    for i, path in enumerate(paths, 1):
        body = {"prompt": prompt}
        if a.size:
            body["size"] = a.size
        try:
            r = s.post(base + "/api/v1/images/generations", json=body, timeout=300)
        except requests.RequestException as e:
            sys.exit(f"spark_image: Open WebUI unreachable: {e}")
        if r.status_code != 200:
            sys.exit(f"spark_image: HTTP {r.status_code}: {r.text[:400]}")
        items = r.json()
        items = items if isinstance(items, list) else [items]
        url = (items[0] or {}).get("url") if items else None
        if not url:
            sys.exit(f"spark_image: no image url in reply: {r.text[:300]}")
        img = s.get(base + url if url.startswith("/") else url, timeout=120)
        if img.status_code != 200 or not img.content:
            sys.exit(f"spark_image: cannot download {url}: HTTP {img.status_code}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(img.content)
        print(path)
    print(f"[spark_image: {len(paths)} image(s), {time.time() - t0:.0f}s]", file=sys.stderr)


if __name__ == "__main__":
    main()
