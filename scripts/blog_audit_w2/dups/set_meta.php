<?php
// set_meta.php <config.php> <backup_dir> [--apply] - 2026-12-19: separate 249 (car inverter) and 251 (inverter for home)
// from 250 (general "how to choose a 12->220 V converter", the strongest page, left as is): H1 (name), meta_title,
// meta_description per language. Body text is not touched. Backup of the rows before writing.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$M = [
 249 => [
  2 => ['Какой автомобильный инвертор выбрать для машины',
        'Автомобильный инвертор: какой выбрать для машины - магазин Radio Shop',
        'В поездке на машине часто нужно подзарядить электрические устройства. В этом поможет автомобильный инвертор - небольшой, но практичный прибор. Разбираем, какой автомобильный инвертор выбрать.'],
  3 => ['Який автомобільний інвертор вибрати для машини',
        'Автомобільний інвертор: який вибрати для машини - магазин Radio Shop',
        'У поїздці машиною часто потрібно підзарядити електричні пристрої. У цьому допоможе автомобільний інвертор - невеликий, але практичний прилад. Розбираємо, який автомобільний інвертор вибрати.'],
 ],
 251 => [
  2 => ['Какой инвертор 12 на 220 вольт выбрать для дома',
        'Инвертор 12 на 220 вольт для дома: какой выбрать - магазин Radio Shop',
        'Обеспечьте питание домашних приборов от аккумулятора с помощью преобразователя 12 в 220 вольт. Какой инвертор выбрать для дома: особенности, применение и подборка моделей.'],
  3 => ['Який інвертор 12 на 220 вольт вибрати для дому',
        'Інвертор 12 на 220 вольт для дому: який вибрати - магазин Radio Shop',
        'Забезпечте живлення домашніх приладів від акумулятора за допомогою перетворювача 12 в 220 вольт. Який інвертор вибрати для дому: особливості, застосування та добірка моделей.'],
 ],
];
$bad = '/[\x{00AB}\x{00BB}\x{2013}\x{2014}\x{201C}\x{201D}\x{2026}]/u';
$backup = [];
foreach ($M as $id => $langs) foreach ($langs as $l => [$n, $t, $d]) {
  if (preg_match($bad, $n . $t . $d)) { fwrite(STDERR, "typographic char in $id/$l\n"); exit(1); }
  $x = $db->query("select blogarticle_id, language_id, name, meta_title, meta_description from oc_oct_blogarticle_description where blogarticle_id=$id and language_id=$l")->fetch_assoc();
  if (!$x) { fwrite(STDERR, "no row $id/$l\n"); exit(1); }
  $backup[] = $x;
  echo "$id/$l H1: " . blog_render($x['name']) . "  ->  $n\n      title: " . blog_render($x['meta_title']) . "  ->  $t\n";
}
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/blog_249_251_meta_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) or exit(1);
echo "backup: $b\n";
$s = $db->prepare("update oc_oct_blogarticle_description set name=?, meta_title=?, meta_description=? where blogarticle_id=? and language_id=?");
foreach ($M as $id => $langs) foreach ($langs as $l => [$n, $t, $d]) {
  [$n, $t, $d] = [blog_store($n), blog_store($t), blog_store($d)];
  $s->bind_param('sssii', $n, $t, $d, $id, $l); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "update $id/$l failed\n"); exit(1); }
}
echo "written\n";
