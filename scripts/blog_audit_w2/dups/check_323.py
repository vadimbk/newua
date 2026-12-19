import re
D='/var/www/ls.radio-shop.com.ua/scripts/blog_audit_w2/dups/a323/'
r=open(D+'new_2.html').read();u=open(D+'new_3.html').read()
t=lambda s:re.findall(r'<(/?\w+)',s);h=lambda s:re.findall(r'href="([^"]+)"',s)
print(t(r)==t(u),h(r)==h(u),h(r),h(u))
for s in(r,u):
    print(s.count('class="art-products"'),'337' in s,'luchshie-tokoizm' in s,'yak-vibrati' in s,[c for c in s if ord(c) in(171,187,8211,8212,8220,8221,8230)],re.findall(r'<(span|style)|style=|&\w+;|<(\w+)>\s*</\1>',s))
print(re.findall(r'<h2>(.*?)</h2>',r))
