import re,html,json,os,sys
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
P=B+'src/www.jakemy.com/product/'
def txt(h):
    h=re.sub(r'<script.*?</script>|<style.*?</style>','',h,flags=re.S)
    h=re.sub(r'</(p|div|li|tr|h\d|br)>|<br\s*/?>','\n',h)
    h=re.sub(r'<[^>]+>','',h)
    h=html.unescape(h).replace('\xa0',' ')
    return re.sub(r'\n\s*\n+','\n',re.sub(r'[ \t]+',' ',h)).strip()
def parse(fn):
    s=open(P+fn,encoding='utf8').read()
    i=s.find('<h1'); j=s.find('Related products',i)
    body=txt(s[i:j if j>0 else None])
    # tables
    specs=[]
    for tb in re.findall(r'<table.*?</table>',s[i:j],flags=re.S):
        for tr in re.findall(r'<tr.*?</tr>',tb,flags=re.S):
            cells=[txt(c).replace('\n',' / ') for c in re.findall(r'<td.*?</td>',tr,flags=re.S)]
            for k in range(0,len(cells)-1,2):
                if cells[k] and cells[k+1]: specs.append([cells[k],cells[k+1]])
    imgs=re.findall(r'data-large_image="([^"]+)"',s)
    if not imgs:
        imgs=re.findall(r'woocommerce-product-gallery__image[^>]*><a href="([^"]+)"',s)
    seen=[];[seen.append(x) for x in imgs if x not in seen]
    return body,specs,seen
if __name__=='__main__':
    for fn in sys.argv[1:]:
        b,sp,im=parse(fn); print('=====',fn); print(b[:2500]); print(sp); print(im)
