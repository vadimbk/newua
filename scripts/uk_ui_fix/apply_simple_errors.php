<?php
/* Field error texts of the Simple checkout (uk) and the Russian caption of the inverter banner.
   usage: apply_simple_errors.php <config.php> <backup.json> [--apply] */
require $argv[1]; $apply = in_array('--apply', $argv); mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$d = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $d->set_charset('utf8'); $p = DB_PREFIX; $log = array();
$s = $d->query("SELECT value v FROM {$p}setting WHERE store_id=0 AND `key`='simple_settings'")->fetch_assoc()['v'];
$o = json_decode($s); $f = strpos($s, '\\u04') === false ? JSON_UNESCAPED_UNICODE : 0; if (strpos($s, '\\/') === false) $f |= JSON_UNESCAPED_SLASHES;
if (json_encode($o, $f) !== $s) die("JSON does not round-trip\n");
$walk = function (&$x, $k, $uk) use (&$walk) { if (is_object($x) || is_array($x)) { foreach ($x as $a => &$v) $walk($v, "$k/$a", $uk || $a === 'uk_ua'); return; }
  if (!$uk || !is_string($x) || strpos($k, '/errorText/') === false) return;
  $n = preg_replace('/має бути від (\d+) до (\d+) символів/u', 'має містити від $1 до $2 символів', $x);
  $n = strtr($n, array('Некоректна адреса електронної пошти!' => 'Неправильна адреса електронної пошти!', 'Адреса вже зареєстрована!' => 'Ця адреса вже зареєстрована!'));
  if ($n !== $x && $x !== 'Ця адреса вже зареєстрована!') { echo "  $x -> $n\n"; $x = $n; } };
$walk($o, '', false); $n = json_encode($o, $f);
if ($n !== $s) $log[] = array("{$p}setting", 'value', "store_id=0 AND `key`='simple_settings'", $s, $n);
foreach ($d->query("SELECT banner_image_id i, title t FROM {$p}banner_image WHERE language_id=2 AND title LIKE '%для бесперебойной работа%'")->fetch_all(MYSQLI_ASSOC) as $b) { echo "  $b[t] -> Инверторы для бесперебойной работы\n"; $log[] = array("{$p}banner_image", 'title', "banner_image_id=$b[i]", $b['t'], 'Инверторы для бесперебойной работы'); }
echo DB_DATABASE, ': rows to change ', count($log), "\n";
if ($apply && $log) { if (is_file($argv[2])) die("backup exists\n"); file_put_contents($argv[2], json_encode($log, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); $d->begin_transaction();
  foreach ($log as $l) { $d->query("UPDATE `$l[0]` SET `$l[1]`='" . $d->real_escape_string($l[4]) . "' WHERE $l[2]"); if ($d->affected_rows != 1) { $d->rollback(); die("affected {$d->affected_rows}\n"); } } $d->commit(); echo "APPLIED\n"; }
