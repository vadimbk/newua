import re,os,glob,json,sys
sys.path.insert(0,'.')
from txtlib import txt
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
codes='SDS7102 P4060 P4100 P7060 ODP3033 CM240 VDS3102 VDS6102 VDS6102A VDS1022I P4305 P4603 SP3051 SP3101 SP3103 SP6053 SP6101 SP6103 HDS1022M-I HDS1021M-N HDS3101M-N HDS2102 HDS242 HDS242S HDS272 B35+ B41T+ OW16B OW18B OW18E OW18A MSO7102TD SDS1022 SDS1102 SDS1202 SDS7102E XDS2102A XDS3202E XDS3104E SDS1104 T5100'.split()
pages={}
for f in glob.glob(B+'src/en.owon.com.cn/productsdetail/**/*.html',recursive=True):
    pages[f]=txt(open(f,encoding='utf8').read())
for c in codes:
    hits=[os.path.basename(f) for f,t in pages.items() if re.search(r'(?<![A-Za-z0-9])'+re.escape(c)+r'(?![A-Za-z0-9])',t)]
    print(c,hits)
