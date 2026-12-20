#!/usr/bin/env python3
"""
Parse the downloaded cables.kiev.ua pages into <base>/content/pages.jsonl, one line per code:
  code, name_ru, name_uk, brand, attrs_ru [[name, value]], attrs_uk, text_ru, text_uk (plain text without the sales paragraph).

Run: python3 -I scripts/tcom/tcom_pages_parse.py --base=save/tcom
"""
import glob
import gzip
import html
import json
import os
import re
import sys

# First words of the sales paragraph that ends every supplier description
CUT = {
    'ru': re.compile('\u0414\u043b\u044f \u043f\u043e\u043a\u0443\u043f\u0430\u0442\u0435\u043b\u0435\u0439 \u0438\u043d\u0442\u0435\u0440\u043d\u0435\u0442[ -]\u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0430'),
    'uk': re.compile('\u0414\u043b\u044f \u043f\u043e\u043a\u0443\u043f\u0446\u0456\u0432 \u0456\u043d\u0442\u0435\u0440\u043d\u0435\u0442[ -]\u043c\u0430\u0433\u0430\u0437\u0438\u043d\u0443'),
}
BRAND = re.compile('(?:\u041f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c|\u0412\u0438\u0440\u043e\u0431\u043d\u0438\u043a):\\s*(?:<[^>]+>\\s*)*([^<]+)')


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', s)))).strip()


def tab(page, name):
    i = page.find('id="%s"' % name)
    if i < 0:
        return ''
    i = page.find('>', i) + 1
    ends = [x for x in (page.find('class="tab-pane', i), page.find('<!--seo_text_end-->', i)) if x > 0]
    return page[i:min(ends)] if ends else page[i:i + 60000]


def text(page, lang):
    d = re.sub(r'\s+', ' ', tab(page, 'tab-description'))
    d = re.sub(r'<(?:br|/p|/li|/h\d|/div|/tr)[^>]*>', '\n', d)
    d = html.unescape(html.unescape(re.sub(r'<[^>]+>', '', d)))
    d = re.sub(r'\s*\n\s*', '\n', re.sub(r'[ \t\xa0]+', ' ', d)).strip()
    return CUT[lang].split(d)[0].strip()


def parse(path, lang):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        page = f.read()
    spec = tab(page, 'tab-specification').split('</table>')[0]
    attrs = [[clean(a), clean(b)] for a, b in re.findall(r'<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>', spec, re.S)]
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
    b = BRAND.search(page)
    return clean(h1.group(1)) if h1 else '', clean(b.group(1)) if b else '', attrs, text(page, lang)


def main():
    base = dict(a[2:].partition('=')[::2] for a in sys.argv[1:])['base']
    out, n = os.path.join(base, 'content', 'pages.jsonl'), 0
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        for ru in sorted(glob.glob(os.path.join(base, 'pages', 'ru', '*.html.gz'))):
            uk = os.path.join(base, 'pages', 'uk', os.path.basename(ru))
            if not os.path.exists(uk):
                continue
            a, b = parse(ru, 'ru'), parse(uk, 'uk')
            f.write(json.dumps({'code': os.path.basename(ru)[:-8], 'name_ru': a[0], 'name_uk': b[0], 'brand': a[1], 'attrs_ru': a[2],
                                'attrs_uk': b[2], 'text_ru': a[3], 'text_uk': b[3]}, ensure_ascii=False) + '\n')
            n += 1
    os.replace(out + '.tmp', out)
    print('%d products -> %s' % (n, out))


if __name__ == '__main__':
    main()
