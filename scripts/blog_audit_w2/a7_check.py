import importlib.util
bad=[0xAB,0xBB,0x2013,0x2014,0x201C,0x201D,0x2026]
for n in ['275','291','240','265','250']:
    s=importlib.util.spec_from_file_location('e',f'a{n}/bf/a7_edits.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    for l,o,nw,r in m.E:
        t=open(f'a{n}/bf/prod/cur_{l}.html',encoding='utf8').read()
        print(n,l,'count',t.count(o),'bad',[hex(c) for c in bad if chr(c) in nw])
    print(n,'edits',len(m.E))
