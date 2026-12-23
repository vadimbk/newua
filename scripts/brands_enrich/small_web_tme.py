"""Parse the TME Amass comparison table saved in src/amass_dealers."""
import re, html, glob
ROOT = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/amass_dealers/'
def table():
    s = open(glob.glob(ROOT + '*ramka*')[0], encoding='utf-8', errors='replace').read()
    rows = re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', s)
    tab = [[html.unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', c))).strip()
            for c in re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', r)] for r in rows]
    tab = [r for r in tab if r]
    head, units = tab[0], tab[1]
    return head, units, {r[0]: r for r in tab[2:] if len(r) == len(head)}
