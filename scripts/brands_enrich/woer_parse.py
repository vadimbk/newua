import re,html,glob,json,os
D='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/woer/'
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def parse(f):
    h=open(f,encoding='utf8',errors='replace').read()
    body=re.sub(r'<script.*?</script>|<style.*?</style>','',h,flags=re.S)
    t=clean(body); k=t.find('3D Printing Filament')
    k2=t.find('Wire&Pipeline Protection Products',0)
    after=t[k+len('3D Printing Filament'):] if k>0 else t
    m=re.match(r'\s*(.*?)\s+(?:Download the manual|Technical Data|Specification Table)',after)
    head=m.group(1) if m else ''
    i=after.find('Technical Data'); feats=after[:i] if i>0 else after[:600]
    tabs=[]
    for tb in re.findall(r'<table.*?</table>',body,flags=re.S):
        rows=[]
        for tr in re.findall(r'<tr.*?</tr>',tb,flags=re.S):
            cells=[clean(c) for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>',tr,flags=re.S)]
            if any(cells): rows.append(cells)
        tabs.append(rows)
    imgs=re.findall(r'src="(/Uploads/[^"]+)"',h)
    pdf=re.findall(r'(/ashx/FileDownload\.ashx\?fileName=[^"\']+)',h)
    sid=os.path.basename(f)[2:-5]
    return {'id':sid,'url':'https://en.woer.com/'+sid.replace('_','/',1).replace('_','/'),'head':head,'features':feats,'tables':tabs,'images':imgs,'pdf':[html.unescape(p) for p in pdf],'file':f}
if __name__=='__main__':
    S=[parse(f) for f in sorted(glob.glob(D+'s_*.html'))]
    json.dump(S,open(D+'series_parsed.json','w'),ensure_ascii=False,indent=0)
    for s in S: print(s['id'],'|',s['head'][:90],'|',len(s['tables']),[len(t) for t in s['tables']])
