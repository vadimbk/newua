#!/usr/bin/env python3
"""a7_233.py - merged 233: drop the unsourced "military / stealth" claim and the 1,5-2 mm figure carried from 295 (rule A7);
images from 295: relative src without cache suffix, size + lazy like other blog images."""
ST = ' loading="lazy" style="max-width:100%;height:auto;" />'
E = {'2': [(' Однако наиболее они востребованы у военных из-за своей "скрытности", так как их можно зафиксировать только в короткий момент излучения импульса.', ''),
           ('Погрешность в 1,5-2 мм не играет', 'Погрешность в несколько миллиметров обычно не играет')],
     '3': [(' Однак найбільше вони затребувані у військових через свою "скритність", оскільки їх можна зафіксувати лише в короткий момент випромінювання імпульсу.', ''),
           ('Похибка в 1,5-2 мм не відіграє', 'Похибка в кілька міліметрів зазвичай не відіграє')]}
IMG = [('https://radio-shop.com.ua/image/catalog/articles/impulsnaya-lazernaya-ruletka.jpg?_t=1703357005', '/image/catalog/articles/impulsnaya-lazernaya-ruletka.jpg'),
       ('https://radio-shop.com.ua/image/catalog/articles/fazovyj-lazernyj-dalnomer.jpg?_t=1703357057', '/image/catalog/articles/fazovyj-lazernyj-dalnomer.jpg')]
import re
from PIL import Image
for l, ed in E.items():
    p = f'a233/new_{l}.html'; s = open(p).read()
    for o, n in ed:
        assert s.count(o) == 1, (l, o[:50]); s = s.replace(o, n)
    for o, n in IMG:
        m = re.search(r'<img alt="([^"]*)" src="%s" />' % re.escape(o), s); assert m, (l, o)
        w, h = Image.open('/var/www/radio-shop.com.ua/html' + n).size; h2 = round(h * 300 / w)
        s = s.replace(m.group(0), '<img src="%s" alt="%s" width="300" height="%d"%s' % (n, m.group(1), h2, ST))
    open(p, 'w').write(s); print(l, 'ok')

# second pass (photos checked): image 1 = two monocular laser rangefinders (pulse) -> accurate alt;
# image 2 = Nikon Forestry Pro II, a pulse monocular, under the "phase" H3 -> deleted (rule: image contradicting the text)
import sys
if '--pass2' in sys.argv:
    for l, alt in (('2', 'Импульсные лазерные дальномеры-монокуляры'), ('3', 'Імпульсні лазерні далекоміри-монокуляри')):
        p = f'a233/new_{l}.html'; s = open(p).read()
        old = {'2': 'Импульсная лазерная рулетка', '3': 'Імпульсна лазерна рулетка'}[l]
        assert s.count('alt="%s"' % old) == 1; s = s.replace('alt="%s"' % old, 'alt="%s"' % alt)
        m = re.search(r'<img src="/image/catalog/articles/fazovyj-lazernyj-dalnomer.jpg"[^>]*>', s); assert m
        s = s.replace(m.group(0), ''); s = s.replace('<p></p>\n', '').replace('<p></p>', '')
        open(p, 'w').write(s); print('pass2', l, 'ok')
