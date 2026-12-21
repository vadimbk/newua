import json,re,html,sys,random
A=json.load(open('../../save/unit_20261221/pass7/after.json'));a=sys.argv[1:]
if a[0]=='r': random.seed(int(a[1])); a=random.sample(sorted(A),int(a[2]))
for p in a:
  c=A[p];print('\n###',p,c['d']['2']['name'])
  for i,v in c['a'].items():print('  ',v['2'][0][:60],'=',v['2'][1][:260])
  t=html.unescape(c['d']['2']['description']);t=re.sub(r'\s*\n\s*','',t);t=re.sub(r'<(p|li|h2|h3|ul|/ul|br)[^>]*>','|',t);t=re.sub(r'<[^>]+>','',t);print('  TEXT:',re.sub(r'\|[\s|]*','| ',t)[:900])
