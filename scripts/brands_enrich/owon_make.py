import re,json,os,html,glob,urllib.parse
from owon_lib import *
cards={str(r[0]):r[3] for r in json.load(open(B+'emt_brand_cards.json'))['OWON']}
DASH='\u2014'*4
# pid: (slug, code)
M={
'898294':('sds-series-digital-oscilloscope','SDS7102'),
'898295':('sds-e-series-digital-oscilloscope','SDS7102E'),
'898291':('sds1000-series-super-economical-type-digital-oscilloscope','SDS1022'),
'898292':('sds1000-series-super-economical-type-digital-oscilloscope','SDS1102'),
'902253':('sds1000-series-super-economical-type-digital-oscilloscope','SDS1202'),
'902254':('sds1000-series-super-economical-type-digital-oscilloscope','SDS1104'),
'898290':('xds2000-series-economical-digital-oscilloscope','XDS2102A'),
'898293':('xds3000-series-touchscreen-digital-oscilloscope','XDS3202E'),
'898289':('xds3000-e-series-touchscreen-digital-oscilloscope','XDS3104E'),
'898301':('vds-series-pc-oscilloscope','VDS3102'),
'898300':('vds-series-pc-oscilloscope','VDS1022I'),
'902251':('vds6000-series-2ch-pc-oscilloscope','VDS6102'),
'902252':('vds6000-series-2ch-pc-oscilloscope','VDS6102A'),
'898302':('owon-p4000-series-1ch-liner-dc-power-supply','P4305'),
'898303':('owon-p4000-series-1ch-liner-dc-power-supply','P4603'),
'898304':('owon-sp-series-1-ch-dc-power-supply','SP3051'),
'902241':('owon-sp-series-1-ch-dc-power-supply','SP3101'),
'902244':('owon-sp-series-1-ch-dc-power-supply','SP3103'),
'902243':('owon-sp-series-1-ch-dc-power-supply','SP6053'),
'902242':('owon-sp-series-1-ch-dc-power-supply','SP6101'),
'902245':('owon-sp-series-1-ch-dc-power-supply','SP6103'),
'902246':('3a-programmable-dc-power-supply','ODP3033'),
'898305':('3a-programmable-dc-power-supply','ODP3033'),
'7793966':('hds200-series-2ch-digital-oscilloscope','HDS2102'),
'902247':('hds200-series-2ch-digital-oscilloscope','HDS242'),
'902248':('hds200-series-2ch-digital-oscilloscope','HDS242S'),
'902249':('hds200-series-2ch-digital-oscilloscope','HDS272'),
'898309':('b41t-4-1-2-digit-digital-multimeter-with-bluetooth','B41T+'),
'898312':('ow18-series-3-5/6-smart-digital-multimeter','OW18A'),
'898313':('ow18-series-3-5/6-smart-digital-multimeter','OW18B'),
'902238':('ow18d/e-4-1-2-smart-digital-multimeter','OW18E'),
}
NE={
'898297':('hds-n-series-digital-oscilloscope','HDS1022M-I','HDS1022M-N','page has HDS1022M-N (2ch 20MHz) only; our code HDS1022M-I is not listed'),
'898298':('hds-n-series-digital-oscilloscope','HDS1021M-N','HDS1022M-N','HDS-N series table lists HDS1022M-N, HDS2062M-N, HDS3102M-N, HDS4202M-N; HDS1021M-N (1 channel) is not listed'),
'898299':('hds-n-series-digital-oscilloscope','HDS3101M-N','HDS3102M-N','HDS-N series table lists HDS3102M-N (2 channels); HDS3101M-N (1 channel) is not listed'),
'898307':('b35t-3-5-6-digit-digital-multimeter-with-bluetooth','B35+','B35T+','page is B35T+; our code B35+ does not appear on the site'),
}
def page_info(slug):
    f=pagefile(slug); s=open(f,encoding='utf8').read()
    t=txt(s); lines=[l.strip() for l in t.split('\n')]
    title=re.search(r'<title>(.*?)</title>',s,flags=re.S).group(1).strip()
    a=lines.index('Product Description') if 'Product Description' in lines else 0
    z=[i for i,l in enumerate(lines) if l.startswith('Application Notes') or l.startswith('Product Category')]
    z=z[0] if z else len(lines)
    skip=('Product Advantages','Model Comparison','Configure Your Instrument','Related Downloads','Related Products','Send Inquiry','Datasheet','Videos','Optional Accessories','General Accessories')
    feat=[l for l in lines[a+1:z] if l and '\t' not in l and l not in skip]
    features='\n'.join(feat)[:3000]
    kit=[];opt=[]
    for m in re.finditer(r'(General Accessories|Standard Accessories|Optional Accessories)\s*</[^>]+>\s*(?:<[^>]+>\s*)*(<table.*?</table>)',s,flags=re.S):
        rows=[[re.sub(r'\s*\n\s*',' ',txt(c)).strip() for c in re.findall(r'<t[dh].*?</t[dh]>',r,flags=re.S)] for r in re.findall(r'<tr.*?</tr>',m.group(2),flags=re.S)]
        items=[' - '.join(x for x in r if x and x!=DASH) for r in rows[1:]]
        (kit if m.group(1)!='Optional Accessories' else opt).extend(items)
    i0=s.find('alt="Datasheet"'); i1=s.find('Application Notes')
    seg=s[i0:i1] if i0>0 and i1>i0 else ''
    imgs=[]
    for m in re.finditer(r'<img[^>]+>',seg):
        a_=m.group(0)
        u=re.search(r'lazy="([^"]+)"',a_) or re.search(r'src="(https://omo-oss-image[^"]+)"',a_)
        if u and 'cms/image' in u.group(1) and 'alt="Datasheet"' not in a_ and 'Send Inquiry' not in a_ and 'alt="Videos"' not in a_: imgs.append(u.group(1))
    imgs=list(dict.fromkeys(imgs))
    v=html.unescape((re.search(r'value="(\[[^"]*)" name="fileList"',s) or [0,''])[1])
    ds=re.findall(r'"filePath":"([^"]+)"',v)
    pdfs=['https://omo-oss-file110.thefastfile.com'+p for p in re.findall(r'href="(/portal-saas[^"]+\.pdf)"',s)]
    return dict(title=title,features=features,kit=kit,opt=opt,images=imgs,datasheets=ds,pdfs=list(dict.fromkeys(pdfs)),tables=tables(s),url='https://en.owon.com.cn/productsdetail/'+slug+'.html')
def row_for(tabs,code):
    out=[]
    for t in tabs:
        if len(t)<2: continue
        hdr=t[0]
        if len(hdr)>=3 and hdr[0].lower().startswith('model'):
            for r in t[1:]:
                if r and r[0].strip().upper()==code.upper(): out.append((hdr,r))
    return out
def build():
    out={}
    for pid,(slug,code) in M.items():
        pi=page_info(slug)
        rr=row_for(pi['tables'],code)
        specs=[[h,v] for h,v in zip(*rr[0])] if rr else []
        out[pid]=dict(name=cards[pid],url=pi['url'],src='en.owon.com.cn',raw='save/brands_20261222/src/en.owon.com.cn/productsdetail/'+os.path.relpath(pagefile(slug),PD),
          model_on_page=code,exact=bool(rr),why=('Model comparison table of the page "%s" has the row "%s"'%(pi['title'].split('-OWON')[0].strip(),code)) if rr else 'row not found',
          row=' | '.join(rr[0][1]) if rr else '',specs=specs,kit=pi['kit'],features=pi['features'],images=pi['images'],ean='',mpn='',
          _datasheets=pi['datasheets'],_pdfs=pi['pdfs'],_opt=pi['opt'])
    return out
if __name__=='__main__':
    out=build()
    json.dump(out,open('/tmp/owon_tmp.json','w'),ensure_ascii=False,indent=1)
    print(len(out),'not exact',[p for p,v in out.items() if not v['exact']])
    for p in ['898294','902246','898312','902247']:
        v=out[p]; print(p,v['specs'],v['kit'],len(v['images']),len(v['features']),[d.split('/')[-1] for d in v['_datasheets']])
