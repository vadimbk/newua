<?php
// 2026-12-19: (1) product 7816212 is WAGO 221-2411 (inline splicing connector, 2 conductors; card photo
// 7556854218_klemma-wago-221-2411.jpg, marking 450V/32A 0,2-4 AWG 18-14) but the card said "WAGO 221 ... 1 wire";
// (2) Intertool cards 903964-903970: sku = number followed by tab characters -> digits only.
// Every replacement must match exactly once; backup of touched rows before any update.
// Usage: lsphp74 fix_221_and_sku.php <config.php> <backup_dir> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$ID = 7816212;
$NAME = [
  2 => [['Клемма WAGO 221 прозрачная с рычагами на 1 провод,', 'Клемма WAGO 221-2411 прозрачная проходная с рычагами на 2 провода,']],
  3 => [['Клема WAGO 221 прозора з важелями на 1 провід,', 'Клема WAGO 221-2411 прозора прохідна з важелями на 2 дроти,']],
];
$DESC = [
  2 => [['Клемма WAGO 221 используется', 'Клемма WAGO 221-2411 используется'],
        ['специальных иструментов', 'специальных инструментов'],
        ['Подходит для одного провода.', 'Соединяет два провода в линию: по одному с каждой стороны.'],
        ['Количество проводов: 1', 'Количество проводов: 2'],
        ['Максимальный ток: 32А', 'Номинальный ток: 32А']],
  3 => [['Клема WAGO 221 використовується', 'Клема WAGO 221-2411 використовується'],
        ['Підходить для одного дроту.', 'З&#39;єднує два дроти в лінію: по одному з кожного боку.'],
        ['Кількість проводів: 1', 'Кількість проводів: 2'],
        ['Максимальний струм: 32А', 'Номінальний струм: 32А'],
        ['Перетин проводів для підключення:', 'Переріз дротів для підключення:']],
];
$SKU = [903964 => '37751', 903965 => '37752', 903966 => '37753', 903967 => '37754', 903968 => '37755', 903969 => '37756', 903970 => '37757'];

function rep($s, $pairs, $what) {
  foreach ($pairs as [$o, $n]) {
    $c = substr_count($s, $o);
    if ($c !== 1) { fwrite(STDERR, "$what: '$o' found $c times\n"); exit(1); }
    $s = str_replace($o, $n, $s);
  }
  return $s;
}
$backup = ['desc' => [], 'sku' => []];
$r = $db->query("select * from oc_product_description where product_id=$ID order by language_id");
while ($x = $r->fetch_assoc()) $backup['desc'][] = $x;
if (count($backup['desc']) !== 2) { fwrite(STDERR, "expected 2 description rows\n"); exit(1); }
$upd = [];
foreach ($backup['desc'] as $x) {
  $l = (int)$x['language_id'];
  $n = rep(blog_render($x['name']), $NAME[$l], "name $l");
  $mt = rep(blog_render($x['meta_title']), $NAME[$l], "meta_title $l");
  $d = rep(blog_render($x['description']), $DESC[$l], "description $l");
  $upd[] = [$l, blog_store($n), blog_store($mt), blog_store($d)];
  echo "$ID/$l name: $n\n";
}
foreach ($SKU as $pid => $clean) {
  $x = $db->query("select product_id, sku from oc_product where product_id=$pid")->fetch_assoc();
  if (!$x || rtrim($x['sku'], "\t") !== $clean || $x['sku'] === $clean) { fwrite(STDERR, "sku of $pid is not '$clean' + tabs\n"); exit(1); }
  if ($db->query("select count(*) c from oc_product where sku='$clean'")->fetch_assoc()['c'] != 0) { fwrite(STDERR, "sku $clean taken\n"); exit(1); }
  $backup['sku'][] = $x;
}
echo count($upd), " description rows, ", count($backup['sku']), " sku rows\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$bfile = rtrim($bdir, '/') . '/wago221_intertool_sku_before_' . date('Ymd_His') . '.json';
if (file_put_contents($bfile, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bfile\n";
$s = $db->prepare("update oc_product_description set name=?, meta_title=?, description=? where product_id=$ID and language_id=?");
foreach ($upd as [$l, $n, $mt, $d]) { $s->bind_param('sssi', $n, $mt, $d, $l); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "update $ID/$l failed\n"); exit(1); } }
$s = $db->prepare("update oc_product set sku=? where product_id=?");
foreach ($SKU as $pid => $clean) { $s->bind_param('si', $clean, $pid); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "sku $pid failed\n"); exit(1); } }
echo "written\n";
