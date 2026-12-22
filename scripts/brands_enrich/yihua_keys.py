import json,re
ms=json.load(open('/tmp/claude-33/s/325420260243/scratchpad/ymodels.json'))
def alts(v):
    v=v.strip()
    m=re.match(r'^([^А-Яа-яЁё]*)',v); core=m.group(1).strip(' +')  if False else m.group(1).strip()
    if not core or not re.search(r'\d',core): return []
    out=[core]
    if core.startswith('Black tips-T-'): out=['Black type 900M-T-'+core[13:],'Black tips-T-'+core[13:]]
    elif core.startswith('900M-T-'): out=[core,'900M-'+core[7:]]
    mm=re.match(r'^(\S+)\s+Pro$',core)
    out2=[]
    for o in out:
        out2.append(o)
        o2=re.sub(r'\s+(с|Pro)$','',o)
        if o2!=o: out2.append(o2)
    return out2
keys={pid:alts(v) for pid,v in ms.items()}
