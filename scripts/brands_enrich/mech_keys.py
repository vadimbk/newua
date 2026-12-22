import json,re
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
cards={r[0]:r[3] for r in json.load(open(B+'emt_brand_cards.json'))['Mechanic']}
rest=[l for l in open(B+'match/Mechanic_rest.txt').read().split()]
def key(n):
    m=re.search(r'(?i)mechanic[\s-]*(.*)',n); s=m.group(1) if m else n
    s=re.split(r',|\(',s)[0].strip()
    s=re.sub(r'^(High-quality Gold|High-quality|RD Series ESD|VS Series|Super-fine Sensor Repair|Gold)\s+','',s)
    return s
