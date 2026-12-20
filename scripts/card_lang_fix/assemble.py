#!/usr/bin/env python3
"""Build data/out.json {"id/lang": {field: {"old":..., "new":...}}} from plan.json + done.json (accepted AI Studio units).
"old" of the description is the rendered prod text the plan was judged against. A card field is emitted only when all its units are done."""
import json, html, re, collections
from lang import *
P = json.load(open(D + 'plan.json')); T = json.load(open(D + 'done.json')); m = load()
import os
MAN = json.load(open(D + 'manual.json')) if os.path.exists(D + 'manual.json') else {}
T.update(MAN)
KIND = {str(u['id']): u for u in json.load(open(D + 'units.json'))}
def shop(i, t):
    """wording already used by the correct part of the catalogue"""
    u = KIND[i]
    if u['dir'] != 'uk': return re.sub(r'(?<![А-Яа-яіїєґ])[\u0406I]+(?![А-Яа-яіїєґ])', lambda q: 'I' * len(q.group(0)), t)
    t = re.sub(r"([Шш])урупокрут", r"\1уруповерт", t)
    t = re.sub(r'(?<![А-Яа-яіїєґ])(м?)А[\s·-]?год(?![а-яіїєґ])', r'\1А*год', t)
    t = re.sub(r'([Нн])ержавн(а|ої|ій|у|ою|і|их|им|ими|ий|ого|ому)(?![а-яіїєґ])', lambda q: q.group(1) + 'ержавіюч' + q.group(2), t)
    t = re.sub(r'([Тт])екстолит', r'\1екстоліт', t)
    t = re.sub(r'([Дд])рачев(?=[а-яіїєґ])', r'\1рачов', t)
    if re.search(r'\bличн(?:ой|ая|ую|ое|ым|ого)\b', u['text'].lower()): t = re.sub(r'([Лл])и(?:чкувальн|цьов)(?=[а-яіїєґ])', r'\1ичков', t)
    t = re.sub(r'([Пп])рофиль(?![а-яіїєґ])', r'\1рофіль', t)
    if u['kind'] == 'name':
        for ru, bad, good in (('по металлу', 'для металу', 'по металу'), ('по дереву', 'для дерева', 'по дереву'), ('по бетону', 'для бетону', 'по бетону'), ('по камню', 'для каменю', 'по каменю')):
            if ru in u['text'].lower(): t = t.replace(bad, good)
    return t
T = {i: shop(i, t) for i, t in T.items()}
INL = re.compile(r'</?[a-zA-Z][^>]*>')
def back(t, tags):
    """put the stored inline tags (attributes included) back by order"""
    it = iter(tags); r = INL.sub(lambda _: next(it), t)
    if next(it, None) is not None: raise ValueError('tags left')
    return r
ALT = json.load(open(D + 'alt.json')); noalt = collections.Counter()
def alts(h, d):
    """translate alt/title values of tags"""
    def v(q):
        i = ALT.get(d + '|' + html.unescape(q.group(2)).strip())
        if i is None: return q.group(0)
        if str(i) not in T: noalt[d] += 1; return q.group(0)
        return '%s="%s"' % (q.group(1), html.escape(html.unescape(T[str(i)]), quote=True).replace('&#x27;', "'"))
    return re.sub(r'<[^>]+>', lambda t: re.sub(r'\b(alt|title)="([^"]*)"', v, t.group(0)), h)
cur = {}
for l in open(D + 'all_prod.jsonl', encoding='utf8'):
    r = json.loads(l); k = '%s/%s' % (r['i'], r['l'])
    if k in P: cur[k] = r
OVR = json.load(open(D + 'override.json')) if os.path.exists(D + 'override.json') else {}
out, wait = {}, collections.Counter()
for k, e in P.items():
    o = {}; r = cur[k]
    if 'd' in e:
        ids = [s[1] for s in e['d']['segs'] if s[0] == 's']
        if all(str(i) in T for i in ids):
            o['description'] = {'old': r['d'], 'new': alts(''.join(s[1] if s[0] == 'x' else back(T[str(s[1])], s[2]) for s in e['d']['segs']), 'uk' if k.endswith('3') else 'ru'), 'mode': e['d']['mode']}
        else: wait['d'] += 1
    name = html.unescape(r['n']).strip(); okn = True
    if 'n' in e:
        if 'new' in e['n']: name = html.unescape(e['n']['new'])
        elif str(e['n']['unit']) in T: name = html.unescape(T[str(e['n']['unit'])])
        else: okn = False; wait['n'] += 1
        if k in OVR and 'name' in OVR[k]: name = html.unescape(OVR[k]['name']); okn = True
        if okn: o['name'] = {'old': r['n'], 'new': html.escape(name, quote=False).replace('"', '&quot;')}
    for f, col in (('t', 'meta_title'), ('m', 'meta_description')):
        if f not in e: continue
        pl = e[f]['parts']
        if not okn or any(u and str(u) not in T for _, u, _ in pl): wait[f] += 1; continue
        v = ''.join(a + (html.unescape(T[str(u)]) if u else '') + b for a, u, b in pl).replace('XNAMEX', name)
        if e[f]['price']: v = v.replace('XPRICEX', e[f]['price'])
        o[col] = {'old': r[f], 'new': html.escape(v.strip(), quote=False).replace('"', '&quot;')}
    for f, v in OVR.get(k, {}).items():
        if f in o: o[f]['new'] = v
    if k.endswith('/2') and 'description' in o:  # Cyrillic I in roman numerals
        o['description']['new'] = re.sub('(?<![А-Яа-яёіїєґ])[\u0406I]{1,3}(?![А-Яа-яёіїєґ])', lambda q: 'I' * len(q.group(0)), o['description']['new'])
    o = {f: v for f, v in o.items() if v['old'] != v['new']}
    for f, v in o.items():
        if f != 'description' and len(v['new']) > 255:  # varchar(255): cut at a sentence end, else at a word end, never inside an entity
            s = v['new'][:255]; q = max(s.rfind('. '), s.rfind('.') if s.endswith('.') else -1); p = s.rfind(' ')
            cutat = q + 1 if q > 120 else p
            v['new'] = s[:cutat].rstrip(' ,;-|\u2708'); wait['cut ' + f] += 1
    if o: out[k] = o
json.dump(out, open(D + 'out.json', 'w'), ensure_ascii=False)
left = collections.Counter()
for k, o in out.items():
    bi = 0 if k.endswith('3') else 1
    for f, v in o.items():
        left['fields ' + f] += 1
        if (RU if bi == 0 else UK).search(txt(v['new'])): left['wrong letters ' + f] += 1
        if 'XNAMEX' in v['new'] or 'XPRICEX' in v['new']: left['placeholder'] += 1
        if f == 'name' and len(html.unescape(v['new'])) > 255: left['name too long'] += 1
print('cards', len({k.split('/')[0] for k in out}), dict(left), 'waiting', dict(wait), 'alt waiting', dict(noalt))
