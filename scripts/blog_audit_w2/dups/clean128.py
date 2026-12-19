import re,sys
KEEP={'p','h2','h3','ul','ol','li','img','a','em','strong','div','br'}
def clean(s):
    # drop span wrappers and style attrs
    s=re.sub(r'</?span\b[^>]*>','',s)
    s=re.sub(r'\s+style="[^"]*"','',s)
    s=re.sub(r'\s+(dir|id|class)="[^"]*"',lambda m:m.group(0) if 'art-products' in m.group(0) else '',s)
    s=re.sub(r'</?b\b[^>]*>','',s)
    s=s.replace('&nbsp;',' ')
    return s
if __name__=='__main__':
    print(clean(open(sys.argv[1],encoding='utf-8').read()))
