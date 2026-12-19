import re, sys, html as H
s = open(sys.argv[1], encoding='utf-8').read()
def tbl(m):
    t = m.group(0); rows = re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S); out = []
    for i, r in enumerate(rows):
        cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S)]
        out.append('| ' + ' | '.join(cells) + ' |')
        if i == 0: out.append('|' + '---|' * len(cells))
    return '\n' + '\n'.join(out) + '\n'
s = re.sub(r'<div style[^>]*><table.*?</table></div>', tbl, s, flags=re.S)
s = re.sub(r'<p><img[^>]*alt="([^"]*)"[^>]*></p>', r'*[фото: \1]*', s)
s = s.replace('<div class="art-products"></div>', '*[блок товаров]*')
s = re.sub(r'<h2>(.*?)</h2>', r'## \1', s)
s = re.sub(r'<a href="([^"]+)">(.*?)</a>', r'[\2](\1)', s)
s = re.sub(r'\t<li>(.*?)</li>', r'- \1', s)
n = [0]
def ol(m):
    items = re.findall(r'- (.*)', m.group(1)); return '\n'.join('%d. %s' % (i + 1, x) for i, x in enumerate(items))
s = re.sub(r'<ol>\n(.*?)\n</ol>', ol, s, flags=re.S)
s = re.sub(r'</?(ul|p)>', '', s)
s = re.sub(r'\n{2,}', '\n', s).replace('\n', '\n\n')
s = re.sub(r'(\| .*\|)\n\n(?=\|)', r'\1\n', s); s = re.sub(r'(\|---[|-]*)\n\n', r'\1\n', s)
s = re.sub(r'(\n- .*)\n\n(?=- )', r'\1\n', s); s = re.sub(r'(\n- .*)\n\n(?=- )', r'\1\n', s)
s = re.sub(r'(\n\d+\. .*)\n\n(?=\d+\. )', r'\1\n', s); s = re.sub(r'(\n\d+\. .*)\n\n(?=\d+\. )', r'\1\n', s)
print(H.unescape(s).strip())
