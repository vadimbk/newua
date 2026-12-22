import json,os,glob,re,urllib.parse
from owon_make import *
FD=B+'src/omo-oss-file110.thefastfile.com/portal-saas/pg2025102817503214548/cms/file/'
def sect(prefix,a,b):
    f=glob.glob(FD+prefix+'*.txt')[0]
    L=open(f,encoding='utf8').read().split('\n')[a-1:b]
    L=[re.sub(r'\s+',' ',l).strip() for l in L if l.strip()]
    return ' / '.join(L), os.path.relpath(f[:-4]+'.pdf',B)
out=build()
SEC={'898312':('7007020100054',107,155,'OW18A/OW18B multimeter'),'898313':('7007020100054',107,155,'OW18A/OW18B multimeter'),
     '902238':('7007020100054',6,106,'OW18D/OW18E multimeter'),'898309':('7007020100045',67,170,'B41T(+) multimeter')}
for pid,(pre,a,b,name) in SEC.items():
    v,pdf=sect(pre,a,b)
    out[pid]['specs'].append(['Technical specifications, datasheet section "%s" (pdftotext of %s, lines joined with " / ")'%(name,pdf),v])
# our cards that are MULTI-model text docs: list manuals for downstream
for pid,v in out.items():
    docs=[]
    for u in v['_datasheets']+v['_pdfs']:
        u=urllib.parse.quote(urllib.parse.unquote(u),safe=':/%&=?+()')
        loc=path_for_local=None
    v['spec_docs']=[urllib.parse.unquote(x) for x in v.pop('_datasheets')+v.pop('_pdfs')]
    v['optional_accessories']=v.pop('_opt')
    v['why']+='; images and features are series-level page content (not model-specific); full technical specification tables are in the PDFs listed in spec_docs (saved under src/omo-oss-file110.thefastfile.com/..., pdftotext .txt next to them)'
for pid,(slug,ours,onpage,why) in NE.items():
    pi=page_info(slug)
    out[pid]=dict(name=cards[pid],url=pi['url'],src='en.owon.com.cn',raw='save/brands_20261222/src/en.owon.com.cn/productsdetail/'+os.path.relpath(pagefile(slug),PD),
      model_on_page=onpage,exact=False,why=why,row='',specs=[],kit=[],features='',images=[],ean='',mpn='')
json.dump(out,open(B+'facts/OWON.json','w'),ensure_ascii=False,indent=1)
ne=[p for p,v in out.items() if not v['exact']]
none=[p for p in cards if p not in out]
open(B+'facts/OWON_summary.txt','w').write('''OWON: cards 44
exact: %d (page model-comparison table has the row of our model; 898305/902246 are two cards with the same ODP3033)
not exact: %d (HDS1022M-I, HDS1021M-N, HDS3101M-N: only sibling HDS1022M-N/HDS3102M-N on the HDS-N page; B35+ vs page B35T+)
none: %d: %s
Site: en.owon.com.cn (direct, curl_cffi for pages; plain curl with Referer for omo-oss-* image/file hosts). All 120 sitemap product pages + 41 category pages fetched, every code of ours searched in the page text.
Specs: model-comparison table row per card (page); OW18A/B/E and B41T+ also the datasheet section for that model (pdftotext). For oscilloscopes/PSU the full spec tables are in user manuals (multi-model layout text, not split per model): listed in spec_docs.
Image-only PDFs (hds200en.pdf, xds2000 marketing material) have no text layer: not read.
Not on the site at all: probes P4060/P4100/P7060/T5100, batteries SDS/XDS series, clamp CM240 (site has CM2100 series only), MSO7102TD, OW16B.
No EAN on pages.
'''%(len(out)-len(ne),len(ne),len(none),'; '.join(cards[p] for p in none)))
print(len(out),len(ne),len(none))
