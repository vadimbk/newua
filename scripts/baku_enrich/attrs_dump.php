<?php
/** attrs_dump.php <config.php> : read only. {"cards": {pid: [[attribute_id, RU name, UK name, RU value, UK value]]}, "cats": {pid: [[RU name, UK name, cards]]}} for the BAKU cards. lsphp74. */
require $argv[1];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$h = function ($s) { return html_entity_decode((string)$s, ENT_QUOTES | ENT_HTML5, 'UTF-8'); };
$rows = function ($q) use ($m) { $r = $m->query($q); if (!$r) { fwrite(STDERR, $m->error); exit(1); } return $r->fetch_all(MYSQLI_ASSOC); };
$c = array(); $k = array(); $by = array();
foreach ($rows("SELECT p.product_id p, a.attribute_id a, MAX(IF(a.language_id=2,a.text,'')) r, MAX(IF(a.language_id=3,a.text,'')) u, (SELECT name FROM oc_attribute_description WHERE attribute_id=a.attribute_id AND language_id=2) nr, (SELECT name FROM oc_attribute_description WHERE attribute_id=a.attribute_id AND language_id=3) nu FROM oc_product p JOIN oc_product_attribute a ON a.product_id=p.product_id WHERE p.manufacturer_id=44 GROUP BY p.product_id, a.attribute_id") as $r) $c[$r['p']][] = array((int)$r['a'], $h($r['nr']), $h($r['nu']), $h($r['r']), $h($r['u']));
$pc = array(); foreach ($rows("SELECT c.product_id p, c.category_id c FROM oc_product_to_category c JOIN oc_product p ON p.product_id=c.product_id WHERE p.manufacturer_id=44") as $r) $pc[$r['p']][] = (int)$r['c'];
$all = array(); foreach ($pc as $x) foreach ($x as $y) $all[$y] = 1;
foreach (array_keys($all) as $y) $by[$y] = $rows("SELECT d.name nr, e.name nu, COUNT(*) n FROM oc_product_to_category c JOIN oc_product_attribute a ON a.product_id=c.product_id AND a.language_id=2 JOIN oc_attribute_description d ON d.attribute_id=a.attribute_id AND d.language_id=2 JOIN oc_attribute_description e ON e.attribute_id=a.attribute_id AND e.language_id=3 WHERE c.category_id=$y GROUP BY a.attribute_id ORDER BY n DESC LIMIT 40");
foreach ($pc as $p => $x) { $s = array(); foreach ($x as $y) foreach ($by[$y] as $r) { $q = $h($r['nr']) . "\t" . $h($r['nu']); $s[$q] = max(isset($s[$q]) ? $s[$q] : 0, (int)$r['n']); } arsort($s); foreach (array_slice($s, 0, 30, true) as $q => $n) $k[$p][] = array_merge(explode("\t", $q), array($n)); }
echo json_encode(array('cards' => $c, 'cats' => $k), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
