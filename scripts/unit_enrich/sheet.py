import json,re,html,sys
from strict import nums,near
D='../../save/unit_20261221/'
F=json.load(open(D+'facts.json'));A=json.load(open(sys.argv[1]))
un=lambda t:re.sub(r'\s+',' ',html.unescape(html.unescape(re.sub(r'<[^>]+>',' ',t)))).strip()
R=[]
for p,c in A.items():
  t=html.unescape(c['d']['2']['description']);u=un(t)
  if re.search('ОСНОВНЫЕ ПАРАМЕТРЫ|ОБЩИЕ ХАРАКТЕРИСТИКИ|ДИАПАЗОНЫ ИЗМЕРЕНИ|-{5}',u):
    seg=[un(x) for x in re.split(r'<br\s*/?>|</?(?:p|li|h\d|div|ul|td|tr)\b[^>]*>|\n',t)];seg=[x for x in seg if x and not re.fullmatch('[-=_ ]+',x)]
    prose=[x for x in seg if len(x)>110 and re.search(r'[.!] |\.$',x)]
    allv=nums(' ; '.join(v['2'][0]+' '+v['2'][1] for v in c['a'].values()));lost=[x for x in seg if x not in prose and any(z>1 and not near(z,allv) for z in nums(re.sub(r'-?[\d.,]+ ?°F','',x)))]
    R.append((p,c['d']['2']['name'],len(u),len(prose),seg,lost,bool(F.get(p,{}).get('intro'))))
if __name__=='__main__':
  print(len(R),'no intro',[r[0] for r in R if not r[6]],'with prose',[(r[0],r[3]) for r in R if r[3]])
  for r in R[:60]:print(r[0],r[1][:45],r[2],'seg',len(r[4]),'lost',[x[:70] for x in r[5]][:4])
