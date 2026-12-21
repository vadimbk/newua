import json,re,collections,sys
D='../../save/unit_20261221'
L=[l.rstrip('\n').split('\t') for l in open(D+'/pass6/left.tsv')]
g=collections.OrderedDict()
for p,k,x in L: g.setdefault(x[:int(sys.argv[1])],[]).append(p)
o=[f"{v[0]}{'+%d'%(len(v)-1) if len(v)>1 else ''} {k}" for k,v in g.items()]
print(len(o));print('\n'.join(o[int(sys.argv[2]):int(sys.argv[3])]))
