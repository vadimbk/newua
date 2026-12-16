#!/usr/bin/env python3
"""Rewrite RU links in uk/*.md to UK URLs (keywords from oc_seo_url on ls, language_id=3); report unknown ones."""
import re, glob
MAP = {
 "payalniki": "payalnyky", "payalnye-stancii": "payalni-stanciyi", "flyusy": "flyusy",
 "vpityvayushchaya-lenta": "vpytuyavoyusha-lenta", "aksessuary": "aksesuary", "pripoy": "prypij",
 "payalnoe-oborudovanie": "payalne-obladnannya", "mikroskopy": "mikroskopy", "multimetry-1": "multymetry",
 "kompressory": "kompresory", "shlangi-vysokogo-davlenija": "shlangy-vysokogo-tysku",
 "fitingi-dlja-pnevmosistem": "fityngy-dlya-pnevmosystem",
 "ustrojstva-podgotovki-i-ochistki-vozduxa": "prystroyi-pidgotovky-ta-ochyshennya-povitrya",
 "instrumenty": "instrumenty", "gajkoverty-pnevmaticheskie": "gajkoverty-pnevmatychni",
 "shlifmashiny-pnevmaticheskie": "shlifmashyny-pnevmatychni", "gazovye-payalniki": "gazovi-payalnyky",
 "svarochnoe-oborudovanye": "zvaryuvalne-obladnannya-sto",
 "chem-payalnik-otlichaetsya-ot-payalnoj-stanczii": "chim-payalnik-vidriznyayetsya-vid-payalnoyi-stancziyi",
 "pripoj-dlya-pajki-alyuminiya": "prypij-dlya-pajky-alyuminiyu",
}
for f in sorted(glob.glob("uk_final/*.md")):
    t = open(f, encoding="utf-8").read()
    def rep(m):
        k = m.group(1)
        if k in MAP:
            return "(https://radio-shop.com.ua/uk/%s)" % MAP[k]
        print("UNMAPPED", f, k)
        return m.group(0)
    t2 = re.sub(r"\(https://radio-shop\.com\.ua/([a-z0-9-]+)\)", rep, t)
    open(f, "w", encoding="utf-8").write(t2)
    print(f, "links:", len(re.findall(r"\]\(https://radio-shop\.com\.ua/uk/", t2)))
