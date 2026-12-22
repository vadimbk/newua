import json,re
C=json.load(open('/var/www/ls.radio-shop.com.ua/save/brands_20261222/emt_brand_cards.json'))
BAD=re.compile(r'^(ON|OFF|\(ON\)|ON-OFF|OFF-ON|ON-ON|OFF-\(ON\)|ON-\(OFF\)|ON-FF|ON-OFF-ON|ON-ON-OFF|ON-ON-ON|ON-ON-ON-ON|\(ON\)-OFF-\(ON\)|\d+V|\d+A|\d+PIN)',re.I)
def model(name):
    n=name.replace('"','')
    m=re.search(r'Daier,?\s+([A-Z0-9][A-Z0-9\-\./]*[A-Z0-9])',n)
    if m and re.search(r'\d',m.group(1)) and not BAD.match(m.group(1)): return m.group(1)
    for t in re.findall(r'[A-Z][A-Z0-9]*[-]?[A-Z0-9][A-Z0-9\-\./]*',n):
        if re.search(r'\d',t) and not BAD.match(t) and not re.match(r'^\d',t): return t
    return ''
def cards():
    return [(str(r[0]),r[1],r[2],r[3],model(r[3])) for r in C['Daier']]
if __name__=='__main__':
    out=[]
    for c in cards(): out.append('%s\t%s\t%s'%(c[0],c[4],c[3][:70]))
    open('/tmp/claude-33/s/325420260243/scratchpad/models.txt','w').write('\n'.join(out))
    print(len(set(c[4] for c in cards())), [c for c in cards() if not c[4]])
