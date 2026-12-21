<?php
/* Owner 2026-12-21: delivery takes 3-5 days, the company desk works till 18:00. Both languages, categories are NOT touched.
   usage: apply_terms.php <site root> <backup dir> [--apply] */
list(, $root, $bak) = $argv; $apply = in_array('--apply', $argv); require "$root/html/config.php"; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$del = array('Доставка 1-3 дні' => 'Доставка 3-5 днів', 'Доставка 1-3 дня' => 'Доставка 3-5 дней');
$F = array('uk-ua/uk-ua.php' => $del, 'ru-ru/ru-ru.php' => $del,
 'uk-ua/information/company.php' => array('з 9 до 19' => 'з 9 до 18', 'після 18:30' => 'після 18:00'),
 'ru-ru/information/company.php' => array('с 9 до 19' => 'с 9 до 18', 'после 18-30' => 'после 18:00'));
$files = array();
foreach (array('html/catalog/language/', 'storage/modification/catalog/language/') as $b) foreach ($F as $f => $m) { $p = "$root/$b$f"; if (!is_file($p)) continue;
  $t = file_get_contents($p); $n = strtr($t, $m); foreach ($m as $a => $x) echo "  $b$f: $a x", substr_count($t, $a), "\n"; if ($n !== $t) $files["$b$f"] = $n; }
$d = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $d->set_charset('utf8'); $P = DB_PREFIX; $log = array();
$u = function ($m) { $r = $m; foreach ($m as $a => $b) $r[trim(json_encode($a), '"')] = trim(json_encode($b), '"'); return $r; };
foreach (array(38, 47) as $id) { $r = $d->query("SELECT setting v FROM {$P}module WHERE module_id=$id")->fetch_assoc(); if (!$r) continue; $n = strtr($r['v'], $u($del));
  if ($n !== $r['v']) { if (json_decode($n) === null) die("module $id: broken JSON\n"); echo "  module $id\n"; $log[] = array("{$P}module", 'setting', "module_id=$id", $r['v'], $n); } }
foreach ($d->query("SELECT information_id i, language_id l, description v FROM {$P}information_description WHERE information_id=15")->fetch_all(MYSQLI_ASSOC) as $r) {
  $n = strtr($r['v'], array('Термін доставки по Україні 1-3 дні' => 'Строк доставки по Україні 3-5 днів', 'Срок доставки по Украине 1-3 дня' => 'Срок доставки по Украине 3-5 дней'));
  $t = preg_replace('/\s+/u', ' ', strip_tags(html_entity_decode($r['v'], ENT_QUOTES, 'UTF-8'))); preg_match_all('/.{0,70}\d ?(?:дн|день|раб|роб).{0,50}/u', $t, $m); foreach ($m[0] as $x) echo "  info 15/$r[l]: ...$x\n";
  if ($n !== $r['v']) { echo "  info 15/$r[l] changes\n"; $log[] = array("{$P}information_description", 'description', "information_id=15 AND language_id=$r[l]", $r['v'], $n); } }
echo DB_DATABASE, ': files ', count($files), ', rows ', count($log), "\n";
if (!$apply) exit; $j = "$bak/db_terms.json"; if (is_file($j)) die("backup exists\n"); if ($log) file_put_contents($j, json_encode($log, JSON_UNESCAPED_UNICODE));
foreach ($files as $f => $n) { $c = "$bak/terms/$f"; if (!is_dir(dirname($c))) mkdir(dirname($c), 0775, true); copy("$root/$f", $c); file_put_contents("$root/$f", $n); }
$d->begin_transaction(); foreach ($log as $l) { $d->query("UPDATE `$l[0]` SET `$l[1]`='" . $d->real_escape_string($l[4]) . "' WHERE $l[2]"); if ($d->affected_rows != 1) { $d->rollback(); die("affected {$d->affected_rows}\n"); } } $d->commit(); echo "APPLIED\n";
