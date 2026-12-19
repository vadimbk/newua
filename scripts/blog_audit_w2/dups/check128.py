import re,sys,subprocess
ru=open('a128/new_2.html',encoding='utf-8').read(); uk=open('a128/new_3.html',encoding='utf-8').read()
tags=lambda s:re.findall(r'<(/?\w+)',s)
print('tags equal',tags(ru)==tags(uk),len(tags(ru)))
hr=lambda s:re.findall(r'href="([^"]*)"',s)
print('hrefs',len(hr(ru)),len(hr(uk)))
for a,b in zip(hr(ru),hr(uk)):print(' ',a,'|',b)
for n,s in(('ru',ru),('uk',uk)):
    print(n,'art-products',s.count('class="art-products"'),'bad127',bool(re.search(r'prodolzhenie|prodovzhennya|blogarticle_id=12[78]',s)),'style',('style=' in s or '<span' in s),
      'forbidden',[c for c in '\u00ab\u00bb\u2013\u2014\u201c\u201d\u2026' if c in s],'entities',re.findall(r'&\w+;|&#\d+;',s))
