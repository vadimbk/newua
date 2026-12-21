import json,re,sys
sys.argv=['x','../../save/unit_20261221/pass7/after.json']
from sheet import R,F
from strict import load
D='../../save/unit_20261221';TM,_=load(D);Q=[]
def feats(f): return [s for s in f.get('feat',[])[:30] if 12<len(s)<330 and not re.search(r'^(Certific|Patent|Video|Occupied)|: ?$|,$',s)][:14]
for r in R:
  f=F.get(r[0],{})
  if not r[3]:
    for s in f.get('intro',[])[:6]:
      if ('i',s) not in TM:Q.append(('i',s))
  for s in feats(f):
    if ('f',s) not in TM:Q.append(('f',s))
Q=list(dict.fromkeys(Q));print(len(Q),sum(len(s) for _,s in Q))
if __name__=='__main__':
  src=open('prompts.py').read();RU=src.split("RULES = '''")[1].split("'''")[0];ids={};buf=[];n=0;z=0
  def fl():
    global buf,n,z
    if buf:n+=1;open(f'{D}/tr8/tr_in_{n:02d}.txt','w').write(RU+'\n'.join(buf)+'\n');buf=[];z=0
  for i,(k,s) in enumerate(Q):
    d=f'{k}{i:04d}';ids[d]=[k,s];buf.append(f'{d}\t{s}');z+=len(s)+12
    if z>7000:fl()
  fl();json.dump(ids,open(f'{D}/tr8/tr_ids.json','w'),ensure_ascii=False);print(n,'files')
