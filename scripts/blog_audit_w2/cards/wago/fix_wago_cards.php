<?php
// Fix WAGO 222-412/413/415 and 2773-2401 product cards against the WAGO datasheets in this dir
// (222-412.txt: 400 V, 32 A, solid/stranded 0.08-2.5, fine-stranded 0.08-4 mm2;
//  2773-2401.txt: 2-conductor, solid 0.75-4, stranded 1.5-4, fine-stranded with ferrule 0.75-1.5 mm2,
//  reusable only with solid conductors). Edits name, meta_title, description, attributes. URLs untouched.
// Every replacement must match exactly once. Backup of all touched rows is written before any update.
// Usage: lsphp74 fix_wago_cards.php <config.php> <backup_dir> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);

$r222ru = [
  ['Рассчитана на соединение многожильных проводов сечением 0,8-2,5 мм2, а также одножильных проводов сечением 0,8-4 мм2.',
   'Рассчитана на соединение одножильных и многожильных проводов сечением 0,08-2,5 мм2, а также гибких (тонкопроволочных) проводов сечением 0,08-4 мм2.'],
  ['Сечение проводов для подключения: 0,8-2,5 мм2; 0,8-4 мм2', 'Сечение проводов для подключения: 0,08-2,5 мм2 (одножильные и многожильные); 0,08-4 мм2 (гибкие)'],
  ['Максимальный ток: 32А', 'Номинальный ток: 32А'],
  ['специальных иструментов', 'специальных инструментов'],
];
$r222uk = [
  ['Розрахована на з&#39;єднання багатожильних дротів перерізом 0,8-2,5 мм2, а також одножильних дротів перерізом 0,8-4 мм2.',
   'Розрахована на з&#39;єднання одножильних і багатожильних дротів перерізом 0,08-2,5 мм2, а також гнучких (тонкодротових) дротів перерізом 0,08-4 мм2.'],
  ['еретин проводів для підключення: 0,8-2,5 мм2; 0,8-4 мм2', 'ереріз дротів для підключення: 0,08-2,5 мм2 (одножильні та багатожильні); 0,08-4 мм2 (гнучкі)'],
  ['Максимальний струм: 32А', 'Номінальний струм: 32А'],
];
$two_ru = [['для быстрого соединения двух проводов', 'для быстрого соединения проводов']];
$two_uk = [['для швидкого з&#39;єднання двох дротів', 'для швидкого з&#39;єднання дротів']];
$name222 = [['0.8-4 мм²', '0.08-4 мм²']];

$P = [
  7816216 => ['name' => [2 => $name222, 3 => $name222], 'desc' => [2 => $r222ru, 3 => $r222uk]],
  7816217 => ['name' => [2 => $name222, 3 => $name222], 'desc' => [2 => array_merge($r222ru, $two_ru), 3 => array_merge($r222uk, $two_uk)]],
  7816218 => ['name' => [2 => $name222, 3 => $name222], 'desc' => [2 => array_merge($r222ru, $two_ru), 3 => array_merge($r222uk, $two_uk)]],
  7816211 => [
    'name' => [2 => [['на 1 провод,', 'на 2 провода,']], 3 => [['на 1 провід,', 'на 2 дроти,']]],
    'desc' => [
      2 => [['Спроектирована для одноразового применения.', 'Повторно использовать клемму можно только с одножильными проводниками.'],
            ['специальных иструментов', 'специальных инструментов'],
            ['Количество проводов: 1', 'Количество проводов: 2'],
            ['Сечение проводов для подключения: 0,75-4 мм2', 'Сечение проводов для подключения: 0,75-4 мм2 (одножильные); 1,5-4 мм2 (многожильные); 0,75-1,5 мм2 (гибкие, с наконечником)'],
            ['Рабочая температура окружающей среды: 85&deg;С', 'Рабочая температура окружающей среды: до 85&deg;С']],
      3 => [['Спроектовано для одноразового застосування.', 'Повторно використовувати клему можна лише з одножильними провідниками.'],
            ['Кількість проводів: 1', 'Кількість проводів: 2'],
            ['Перетин проводів для підключення: 0,75-4 мм2', 'Переріз дротів для підключення: 0,75-4 мм2 (одножильні); 1,5-4 мм2 (багатожильні); 0,75-1,5 мм2 (гнучкі, з наконечником)'],
            ['Робоча температура довкілля: 85&deg;С', 'Робоча температура довкілля: до 85&deg;С']],
    ]],
];
// attribute text edits for the 222 cards (both languages): voltage and cross-section
$A = [['450В', '400В'], ['0.8-4', '0.08-4']];

function rep($s, $pairs, $what) {
  foreach ($pairs as [$o, $n]) {
    $c = substr_count($s, $o);
    if ($c !== 1) { fwrite(STDERR, "$what: '$o' found $c times\n"); exit(1); }
    $s = str_replace($o, $n, $s);
  }
  return $s;
}

$ids = implode(',', array_keys($P));
$backup = ['desc' => [], 'attr' => []];
$r = $db->query("select * from oc_product_description where product_id in ($ids)");
while ($x = $r->fetch_assoc()) $backup['desc'][] = $x;
$r = $db->query("select * from oc_product_attribute where product_id in (7816216,7816217,7816218)");
while ($x = $r->fetch_assoc()) $backup['attr'][] = $x;

$upd = [];
foreach ($backup['desc'] as $x) {
  $id = (int)$x['product_id']; $l = (int)$x['language_id'];
  if (!isset($P[$id]['desc'][$l])) { fwrite(STDERR, "unexpected language $id/$l\n"); exit(1); }
  $name = rep(blog_render($x['name']), $P[$id]['name'][$l], "$id/$l name");
  $mt = rep(blog_render($x['meta_title']), $P[$id]['name'][$l], "$id/$l meta_title");
  $desc = rep(blog_render($x['description']), $P[$id]['desc'][$l], "$id/$l description");
  $upd[] = [$id, $l, blog_store($name), blog_store($mt), blog_store($desc)];
  echo "$id/$l name: $name\n";
}
$aupd = [];
foreach ($backup['attr'] as $x) {
  $t = $x['text']; $n = $t;
  foreach ($A as [$o, $nn]) if (strpos($n, $o) !== false && strpos($n, '0.08-4') === false) $n = str_replace($o, $nn, $n);
  if ($n !== $t) { $aupd[] = [(int)$x['product_id'], (int)$x['attribute_id'], (int)$x['language_id'], $n]; echo "attr {$x['product_id']}/{$x['language_id']}/{$x['attribute_id']}: $t -> $n\n"; }
}
echo count($upd), " description rows, ", count($aupd), " attribute rows\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$bfile = rtrim($bdir, '/') . '/wago_cards_before_' . date('Ymd_His') . '.json';
if (file_put_contents($bfile, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bfile\n";
$s = $db->prepare("update oc_product_description set name=?, meta_title=?, description=? where product_id=? and language_id=?");
foreach ($upd as [$id, $l, $n, $mt, $d]) {
  $s->bind_param('sssii', $n, $mt, $d, $id, $l); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "update $id/$l affected {$s->affected_rows}\n"); exit(1); }
}
$s = $db->prepare("update oc_product_attribute set text=? where product_id=? and attribute_id=? and language_id=?");
foreach ($aupd as [$id, $a, $l, $t]) {
  $s->bind_param('siii', $t, $id, $a, $l); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "attr $id/$a/$l affected {$s->affected_rows}\n"); exit(1); }
}
echo "written\n";
