#!/usr/bin/env python3
"""alt_323.py - merged 323 had two images without alt (from old 323): alt describes the photo (rule A8), size + lazy like other blog images."""
ST = ' loading="lazy" style="max-width:100%;height:auto;" />'
A = {'2': {'tokovye-kleshchi-vidy.jpg': ('Электрик измеряет ток токовыми клещами в электрощите', 500, 333),
           'kakie-tokovye-kleshchi-luchshe.jpg': ('Цифровые токовые клещи с поворотным переключателем', 500, 375)},
     '3': {'tokovye-kleshchi-vidy.jpg': ('Електрик вимірює струм струмовимірювальними кліщами в електрощиті', 500, 333),
           'kakie-tokovye-kleshchi-luchshe.jpg': ('Цифрові струмовимірювальні кліщі з поворотним перемикачем', 500, 375)}}
for l, imgs in A.items():
    p = f'a323/new_{l}.html'; s = open(p).read()
    for f, (alt, w, h) in imgs.items():
        o = '<img src="/image/catalog/blog/2025/%s" />' % f
        assert s.count(o) == 1, (l, f)
        s = s.replace(o, '<img src="/image/catalog/blog/2025/%s" alt="%s" width="%d" height="%d"%s' % (f, alt, w, h, ST))
    open(p, 'w').write(s); print(l, 'ok')
