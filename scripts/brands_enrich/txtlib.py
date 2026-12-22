import re,html
def txt(h):
    h=re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->','',h,flags=re.S)
    h=re.sub(r'</(p|div|li|tr|h\d|table|ul)>|<br\s*/?>','\n',h)
    h=re.sub(r'</t[dh]>',' \t ',h)
    h=re.sub(r'<[^>]+>','',h)
    h=html.unescape(h).replace('\xa0',' ')
    h=re.sub(r'[ ]+',' ',h)
    return re.sub(r'\n\s*\n+','\n',h).strip()
