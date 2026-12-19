<?php
// fix_four.php <config.php> <backup_dir> [--apply] - 2026-12-19, cards found during the blog audit:
// 7809683 HOEGERT HT2C340: 3 tips (E10) for the 4 V battery iron HT2C315 (hoegert.in product page, HT2C315 manual: iron max 450 C);
//          "Ot 1000 C" in name/title/attribute is garbage -> removed (attribute deleted), set size and iron added.
// 7804414 Goot ST-70: goot.jp - fold-away tip cleaner with a SPONGE, 60x110x60 mm, 70 g, spare sponge ST-70/75SP.
// 7790769 "SAA-500W": the card photos show Santer SAA-500, 500 W, DC 12 V to AC 220 V; no maker data -> only what the
//          housing says; waveform/peak power stated as not specified.
// 7805179 YATO YT-81480: modified sine wave (official TOYA shop toya24.pl, a250/dl/toya24_81480.txt); UK MT garbage "12 st." fixed.
// Every replacement must match exactly once (name and meta_title: at least once). URLs: see fix_four_slug (HT2C340 only).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$SAA_RU = "<p>Инвертор Santer SAA-500 преобразует постоянное напряжение 12 В от аккумулятора в переменное 220 В для питания бытовых приборов.</p>\n\n<p><strong>Характеристики (по маркировке на корпусе)</strong></p>\n\n<ul>\n\t<li>Мощность: 500 Вт.</li>\n\t<li>Входное напряжение: 12 В постоянного тока.</li>\n\t<li>Выходное напряжение: 220 В переменного тока.</li>\n\t<li>Металлический корпус с ребрами охлаждения.</li>\n</ul>\n\n<p>Форма выходного напряжения (чистая или модифицированная синусоида) и пиковая мощность в описании модели не указаны. Перед подключением техники с электродвигателем уточните эти параметры у менеджера.</p>";
$SAA_UK = "<p>Інвертор Santer SAA-500 перетворює постійну напругу 12 В від акумулятора на змінну 220 В для живлення побутових приладів.</p>\n\n<p><strong>Характеристики (за маркуванням на корпусі)</strong></p>\n\n<ul>\n\t<li>Потужність: 500 Вт.</li>\n\t<li>Вхідна напруга: 12 В постійного струму.</li>\n\t<li>Вихідна напруга: 220 В змінного струму.</li>\n\t<li>Металевий корпус із ребрами охолодження.</li>\n</ul>\n\n<p>Форму вихідної напруги (чиста чи модифікована синусоїда) і пікову потужність в описі моделі не вказано. Перед підключенням техніки з електродвигуном уточніть ці параметри в менеджера.</p>";
$P = [
 7809683 => ['name' => [2 => [['От 1000 °С (HT2C340)', 'HT2C315, 3 шт. (HT2C340)']],
                         3 => [['Від 1000 °С (HT2C340)', 'HT2C315, 3 шт. (HT2C340)']]],
             'title_extra' => [3 => [['(HT2C340)-', '(HT2C340) -']]],
             'desc' => [2 => [], 3 => []], 'del_attr' => ['От 1000 °С', 'Від 1000 °С']],
 7804414 => ['name' => [2 => [['Очиститель жал Goot ST-70', 'Очиститель жал Goot ST-70 с губкой']], 3 => [['Очищувач жал Goot ST-70', 'Очищувач жал Goot ST-70 з губкою']]],
             'desc' => [2 => [['Goot ST-70 &ndash; это портативный раскладной очиститель жал, который можно хранить в ящике для инструментов.',
                               'Goot ST-70 - раскладной очиститель жал паяльника с губкой, который можно хранить в ящике для инструментов. Губку перед работой смачивают водой: сухая она тонкая, при смачивании разбухает. Сменная губка - Goot ST-70/75SP.'],
                              ['<li>Габариты: 60 мм &times; 110 мм &times; 60 мм.</li>', "<li>Габариты: 60 мм &times; 110 мм &times; 60 мм.</li>\n\t<li>Вес: 70 г.</li>"]],
                        3 => [['Goot ST-70 &ndash; це портативний розкладний очищувач жал, який можна зберігати в ящику для інструментів.',
                               'Goot ST-70 - розкладний очищувач жал паяльника з губкою, який можна зберігати в ящику для інструментів. Губку перед роботою змочують водою: суха вона тонка, після змочування набрякає. Змінна губка - Goot ST-70/75SP.'],
                              ['<li>Габарити: 60 мм &times; 110 мм &times; 60 мм.</li>', "<li>Габарити: 60 мм &times; 110 мм &times; 60 мм.</li>\n\t<li>Вага: 70 г.</li>"]]]],
 7790769 => ['name' => [2 => [['Инвертор 12V в 220V SAA-500W + USB', 'Инвертор 12V в 220V Santer SAA-500, 500 Вт + USB']],
                         3 => [['Інвертор 12V до 220V SAA-500W + USB', 'Інвертор 12V до 220V Santer SAA-500, 500 Вт + USB']]],
             'desc_full' => [2 => $SAA_RU, 3 => $SAA_UK]],
 7805179 => ['name' => [2 => [['150Вт YATO YT-81480', '150Вт YATO YT-81480, модифицированная синусоида']], 3 => [['150Вт YATO YT-81480', '150Вт YATO YT-81480, модифікована синусоїда']]],
             'desc' => [2 => [['<li>Выходное напряжение: 230 В.</li>', "<li>Выходное напряжение: 230 В.</li>\n\t<li>Форма выходного напряжения: модифицированная синусоида.</li>"]],
                        3 => [['<li>Вхідна напруга: 12 ст.</li>', '<li>Вхідна напруга: 12 В.</li>'], ['<li>Робоча вхідна напруга: 11-15 ст.</li>', '<li>Робоча вхідна напруга: 11-15 В.</li>'],
                              ['<li>Вихідна напруга: 230 Ст.</li>', "<li>Вихідна напруга: 230 В.</li>\n\t<li>Форма вихідної напруги: модифікована синусоїда.</li>"],
                              ['коротке замикання, перегрів, навантаження,', 'коротке замикання, перегрів, перевантаження,']]]],
];
function rep($s, $pairs, $what, $exact) {
  foreach ($pairs as [$o, $n]) { $c = substr_count($s, $o);
    if ($exact ? $c !== 1 : $c < 1) { fwrite(STDERR, "$what: '$o' found $c times\n"); exit(1); }
    $s = str_replace($o, $n, $s); }
  return $s;
}
$bad = '/[\x{00AB}\x{00BB}\x{2013}\x{2014}\x{201C}\x{201D}\x{2026}]/u';
$backup = ['desc' => [], 'attr' => []]; $upd = []; $adel = [];
foreach ($P as $id => $c) for ($l = 2; $l <= 3; $l++) {
  $x = $db->query("select product_id, language_id, name, meta_title, description from oc_product_description where product_id=$id and language_id=$l")->fetch_assoc();
  $backup['desc'][] = $x;
  $n = rep(blog_render($x['name']), $c['name'][$l], "$id/$l name", false);
  $t = blog_render($x['meta_title']); foreach (array_merge($c['name'][$l], $c['title_extra'][$l] ?? []) as [$o, $nn]) $t = str_replace($o, $nn, $t);
  $d = isset($c['desc_full']) ? $c['desc_full'][$l] : rep(blog_render($x['description']), $c['desc'][$l], "$id/$l desc", true);
  if (preg_match($bad, $n . $t . (isset($c['desc_full']) ? $d : ''))) { fwrite(STDERR, "typographic char $id/$l\n"); exit(1); }
  $upd[] = [$id, $l, $n, $t, $d]; echo "$id/$l name: $n\n      title: $t\n";
  foreach ($c['del_attr'] ?? [] as $txt) { $r = $db->query("select * from oc_product_attribute where product_id=$id and language_id=$l and text='" . $db->real_escape_string($txt) . "'");
    while ($a = $r->fetch_assoc()) { $backup['attr'][] = $a; $adel[] = [$id, (int)$a['attribute_id'], $l]; } }
}
echo count($upd), " description rows, attributes to delete: ", count($adel), "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/four_cards_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) or exit(1);
echo "backup: $b\n";
$s = $db->prepare("update oc_product_description set name=?, meta_title=?, description=? where product_id=? and language_id=?");
foreach ($upd as [$id, $l, $n, $t, $d]) { [$n, $t, $d] = [blog_store($n), blog_store($t), blog_store($d)]; $s->bind_param('sssii', $n, $t, $d, $id, $l); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "update $id/$l failed\n"); exit(1); } }
$s = $db->prepare("delete from oc_product_attribute where product_id=? and attribute_id=? and language_id=?");
foreach ($adel as [$id, $a, $l]) { $s->bind_param('iii', $id, $a, $l); $s->execute(); if ($s->affected_rows !== 1) { fwrite(STDERR, "attr $id/$a/$l failed\n"); exit(1); } }
echo "written\n";
