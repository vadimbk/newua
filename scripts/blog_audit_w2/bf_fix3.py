#!/usr/bin/env python3
"""bf_fix3.py - backfill A5/A6 + links to q=0/stale cards (owner 2026-12-19): off-topic store links -> relevant
categories, filler/stale phrases removed, product links without stock -> category or plain text.
Each edit must match exactly once. Input aNNN/bf/prod/cur_L.html, output aNNN/bf/new_L.html."""
import os
W = os.path.dirname(os.path.abspath(__file__))


def para(aid, l, a, b):
    t = open(f'{W}/a{aid}/bf/prod/cur_{l}.html').read()
    i = t.rfind('<p>', 0, t.index(a)); j = t.index('</p>', t.index(b)) + 4
    return t[i:j]


E = {
 ('312', '2'): [('<li><a href="/payalnye-stancii">паяльные станции </a>и <a href="/payalnoe-oborudovanie">паяльное оборудование</a>;</li>\n\t<li><a href="/payalniki">паяльники</a>;</li>\n\t<li><a href="/tretji-ruki">третьи руки</a>;</li>\n\t<li><a href="/pripoy">припой</a>.</li>',
                 '<li><a href="/istochniki-bespereboynogo-pitaniya-ibp">источники бесперебойного питания</a>;</li>\n\t<li><a href="/akkumulyatoru">аккумуляторы</a>;</li>\n\t<li><a href="/ustrojstva-zarjadnye-i-pusko-zarjadnye-dlja-akb">зарядные устройства для АКБ</a>.</li>')],
 ('312', '3'): [('<li><a href="/uk/payalni-stanciyi">паяльні станції</a> та <a href="/uk/payalne-obladnannya">паяльне обладнання</a>;</li>\n\t<li><a href="/uk/payalnyky">паяльники</a>;</li>\n\t<li><a href="/uk/treti-ruky">треті руки</a>;</li>\n\t<li><a href="/uk/prypij">припій</a>.</li>',
                 '<li><a href="/uk/dzherela-bezperebijnogo-zhyvlennya-dbzh">джерела безперебійного живлення</a>;</li>\n\t<li><a href="/uk/akumulyatoru">акумулятори</a>;</li>\n\t<li><a href="/uk/prystroyi-zaryadni-ta-pusko-zaryadni-dlya-akb">зарядні пристрої для АКБ</a>.</li>')],
 ('291', '2'): [('Своим покупателям мы также предлагаем такие <a href="/izmeritelnye-pribory">измерительные приборы</a> как токовые клещи и пирометры. У нас также есть <a href="/payalnye-stancii">паяльные станции</a>. В ассортименте керамические и нихромовые <a href="/payalniki">паяльники</a>. Есть такое <a href="/payalnoe-oborudovanie">паяльное оборудование</a>, как выжигатели по дереву и технические фены. В широком ассортименте представлены и <a href="/aksessuary">аксессуары</a>: запасные фильтры, сменные жала, флаконы для флюса. Есть <a href="/avtoinstrument">автоинструмент</a>, а также <a href="/instrumenty">инструмент</a> для выполнения разных работ.',
                 'Своим покупателям мы также предлагаем <a href="/tokovye-kleshchi">токовые клещи</a> и другие <a href="/izmeritelnye-pribory">измерительные приборы</a>. Для обслуживания аккумулятора есть <a href="/ustrojstva-zarjadnye-i-pusko-zarjadnye-dlja-akb">зарядные и пуско-зарядные устройства для АКБ</a>, а чтобы питать бытовые приборы от автомобильного аккумулятора - <a href="/preobrazovateli-napryazheniya">инверторы</a>. Есть также <a href="/avtoinstrument">автоинструмент</a>.')],
 ('291', '3'): [('Своїм покупцям ми також пропонуємо такі <a href="/uk/vymiryuvalni-prylady">вимірювальні прилади</a>, як струмові кліщі та пірометри. У нас також є <a href="/uk/payalni-stanciyi">паяльні станції</a>. В асортименті - керамічні та ніхромові <a href="/uk/payalnyky">паяльники</a>. Є таке <a href="/uk/payalne-obladnannya">паяльне обладнання</a>, як випалювачі для дерева та технічні фени. У широкому асортименті представлені й <a href="/uk/aksesuary">аксесуари</a>: запасні фільтри, змінні жала, флакони для флюсу. Є <a href="/uk/avtoinstrument">автоінструмент</a>, а також <a href="/uk/instrumenty">інструмент</a> для виконання різних робіт.',
                 'Своїм покупцям ми також пропонуємо <a href="/uk/strumovymiryuvalni-klishi">струмовимірювальні кліщі</a> та інші <a href="/uk/vymiryuvalni-prylady">вимірювальні прилади</a>. Для обслуговування акумулятора є <a href="/uk/prystroyi-zaryadni-ta-pusko-zaryadni-dlya-akb">зарядні та пуско-зарядні пристрої для АКБ</a>, а щоб живити побутові прилади від автомобільного акумулятора - <a href="/uk/peretvoryuvachi-naprugy">інвертори</a>. Є також <a href="/uk/avtoinstrument">автоінструмент</a>.')],
 ('229', '2'): [('работает уже 10 лет, поэтому мы знаем все о качественном измерительном оборудовании, радиотехнике и инструментах.', 'много лет продает измерительное оборудование, радиотехнику и инструменты.')],
 ('229', '3'): [('працює вже 10 років, тому ми знаємо все про якісне вимірювальне обладнання, радіотехніку та інструменти.', 'багато років продає вимірювальне обладнання, радіотехніку та інструменти.')],
 ('204', '2'): [('<p>Для многих мастеров параметр массы двигателя - серьезная сложность из-за отсутствия применения осциллографа в ремонте. Проблема', '<p>Проблема')],
 ('204', '3'): [('<p>Для багатьох майстрів параметр маси двигуна - серйозна складність через відсутність застосування осцилографа у ремонті. Проблема', '<p>Проблема')],
 ('284', '2'): [(' Это и автомобили, стоящие в гаражах, и автономные потребители, которым батарея пока не нужна.', ''),
                ('<p>Неудивительно, что многие считают этот параметр важным. Батареи', '<p>Батареи')],
 ('284', '3'): [(' Це і автомобілі, що стоять у гаражах, і автономні споживачі, яким батарея поки що не потрібна.', ''),
                ('<p>Не дивно, що багато хто вважає цей параметр важливим. Батареї', '<p>Батареї')],
 ('99', '2'): [('<a href="/multimetr-universalnyy-dt830b">Tech DT830B</a>', 'Tech DT830B')],
 ('99', '3'): [('<a href="/uk/multymetr-universalnyj-digital-tech-dt830b">Tech DT830B</a>', 'Tech DT830B')],
 ('51', '2'): [('<a href="/pripoj-pos-61-2mm-bez-fljusa-1-kg">ПОС-61</a>', '<a href="/pripoy">ПОС-61</a>')],
 ('51', '3'): [('<a href="/uk/prypij-ukrayina-pos-61-2-mm-bez-flyusu-1-kg">ПОС-61</a>', '<a href="/uk/prypij">ПОС-61</a>')],
 ('250', '2'): [(para('250', '2', 'suoer-saa-1000c', 'sus-500va'),
                 '<p>Модели, которые сейчас есть в наличии, собраны в блоке товаров к этой статье и в <a href="/preobrazovateli-napryazheniya">разделе инверторов</a>. При выборе смотрите в паспорте и вольт-амперы, и ватты: для инвертора ограничением служат оба значения. Если аккумулятор нужно заряжать от сети или от солнечной панели, ищите модель со встроенным зарядным устройством или контроллером заряда.</p>')],
 ('250', '3'): [(para('250', '3', 'suoer-saa-1000c', 'sus-500va'),
                 '<p>Моделі, які зараз є в наявності, зібрано в блоці товарів до цієї статті та в <a href="/uk/peretvoryuvachi-naprugy">розділі інверторів</a>. Під час вибору дивіться в паспорті і вольт-ампери, і вати: для інвертора обмеженням є обидва значення. Якщо акумулятор потрібно заряджати від мережі або від сонячної панелі, шукайте модель із вбудованим зарядним пристроєм або контролером заряду.</p>')],
}
for aid in sorted({a for a, _ in E}):
    for l in '23':
        s = open(f'{W}/a{aid}/bf/prod/cur_{l}.html').read()
        for o, n in E.get((aid, l), []):
            assert s.count(o) == 1, (aid, l, s.count(o), o[:70]); s = s.replace(o, n)
        open(f'{W}/a{aid}/bf/new_{l}.html', 'w').write(s)
        print(aid, l, 'ok')
