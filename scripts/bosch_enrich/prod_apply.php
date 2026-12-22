<?php
/**
 * Bring the finished BOSCH cards (copy of yato_enrich/prod_apply.php) of ls to prod: texts, names with meta, attributes, photos (plan.json of prod_plan.py). lsphp74.
 *   plan|apply <config.php> <work dir>   apply: one transaction; stops when a card changed since the plan or a photo is not copied; journal before_<db>_*.json; everything is read back before COMMIT
 *   rollback   <config.php> <journal>    puts the cards back; attributes created for the deploy stay, unused
 * Prices, stock, URLs, categories, codes and status are never touched.
 */
ini_set('memory_limit', '4G'); list(, $mode, $cfg, $dir) = $argv; require $cfg; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4'); $root = dirname($cfg) . '/image/';
$F = array('name', 'description', 'tag', 'meta_title', 'meta_description', 'meta_keyword', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title');
$e = function ($v) use ($m) { return $v === null ? 'NULL' : "'" . $m->real_escape_string($v) . "'"; };
function state($m, $ids, $F) { $o = array();
	foreach (array_chunk($ids, 1000) as $c) { $in = implode(',', array_map('intval', $c));
		foreach ($m->query("SELECT product_id p, image FROM oc_product WHERE product_id IN ($in)") as $r) $o[$r['p']] = array('text' => array(), 'image' => $r['image'], 'images' => array(), 'attrs' => array());
		foreach ($m->query("SELECT product_id p, language_id l, " . implode(',', $F) . " FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN ($in)") as $r) { $p = $r['p']; $l = $r['l']; unset($r['p'], $r['l']); $o[$p]['text'][$l] = $r; }
		foreach ($m->query("SELECT product_id p, attribute_id a, language_id l, text t FROM oc_product_attribute WHERE product_id IN ($in) ORDER BY product_id, attribute_id, language_id") as $r) $o[$r['p']]['attrs'][$r['a']][$r['l']] = $r['t'];
		foreach ($m->query("SELECT product_image_id id, product_id p, image i, sort_order s FROM oc_product_image WHERE product_id IN ($in) ORDER BY product_id, sort_order, product_image_id") as $r) $o[$r['p']]['images'][] = array((int)$r['id'], $r['i'], (int)$r['s']);
	}
	return $o;
}
$bulk = function ($head, &$v, $min) use ($m) { if (count($v) >= $min && $v) { $m->query($head . implode(',', $v)); $v = array(); } };
$attrs = function ($set) use ($m, $e, $bulk) { $ids = array_map('intval', array_keys($set)); foreach (array_chunk($ids, 1000) as $c) $m->query('DELETE FROM oc_product_attribute WHERE product_id IN (' . implode(',', $c) . ')');
	$v = array(); $h = 'INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES '; foreach ($set as $p => $A) { foreach ($A as $a => $x) foreach ($x as $l => $t) $v[] = '(' . (int)$p . ',' . (int)$a . ',' . (int)$l . ',' . $e($t) . ')'; $bulk($h, $v, 500); } $bulk($h, $v, 1); };
$pics = function ($set, $keep) use ($m, $e, $bulk) { foreach (array_chunk(array_map('intval', array_keys($set)), 1000) as $c) $m->query('DELETE FROM oc_product_image WHERE product_id IN (' . implode(',', $c) . ')');
	$v = array(); $h = 'INSERT INTO oc_product_image (product_image_id, product_id, image, sort_order) VALUES '; foreach ($set as $p => $I) { foreach ($I as $i) $v[] = '(' . ($keep && $i[0] ? (int)$i[0] : 'NULL') . ',' . (int)$p . ',' . $e($i[1]) . ',' . (int)$i[2] . ')'; $bulk($h, $v, 500); } $bulk($h, $v, 1); };
$text = function ($p, $l, $row) use ($m, $e, $F) { $s = array(); foreach ($row as $f => $v) if (in_array($f, $F, true)) $s[] = "`$f`=" . $e($v); if ($s) $m->query('UPDATE oc_product_description SET ' . implode(',', $s) . ' WHERE product_id=' . (int)$p . ' AND language_id=' . (int)$l); };
if ($mode == 'rollback') { $J = json_decode(file_get_contents($dir), true); $m->begin_transaction(); foreach ($J as $p => $c) { foreach ($c['text'] as $l => $r) $text($p, $l, $r); $m->query("UPDATE oc_product SET image={$e($c['image'])} WHERE product_id=" . (int)$p); } $attrs(array_column_keep($J, 'attrs')); $pics(array_column_keep($J, 'images'), true); $m->commit(); exit(count($J) . " cards rolled back\n"); }
function array_column_keep($a, $k) { $o = array(); foreach ($a as $p => $c) $o[$p] = $c[$k]; return $o; }
$P = json_decode(file_get_contents("$dir/plan.json"), true); if ($P['db'] !== DB_DATABASE) exit("the plan is for {$P['db']}\n"); $ids = array_keys($P['cards']);
$miss = 0; foreach (file("$dir/files.txt", FILE_IGNORE_NEW_LINES) as $f) if (!is_file($root . $f)) $miss++;
if ($mode == 'apply') $m->begin_transaction();
$S = state($m, $ids, $F); $bad = array(); foreach ($P['cards'] as $p => $c) if (!isset($S[$p]) || $S[$p] != $c['before']) $bad[] = $p;
echo count($ids), ' cards, changed since the plan ', count($bad), ' ', implode(',', array_slice($bad, 0, 10)), ", photos not copied $miss\n"; if ($mode != 'apply') exit; if ($bad || $miss) { $m->rollback(); exit("stop, nothing written\n"); }
$j = "$dir/before_" . DB_DATABASE . '_' . date('Ymd_His') . '.json'; if (!file_put_contents($j, json_encode($S, JSON_UNESCAPED_UNICODE))) { $m->rollback(); exit("no journal, stop\n"); }
try {
	$new = array(); foreach ($P['new'] as $k => $x) { $m->query('INSERT INTO oc_attribute SET attribute_group_id=' . (int)$x[2] . ', sort_order=0'); $new[$k] = $m->insert_id; $m->query("INSERT INTO oc_attribute_description (attribute_id, language_id, name) VALUES ({$new[$k]},2,{$e($x[0])}),({$new[$k]},3,{$e($x[1])})"); }
	$A = $I = array(); $W = $S;
	foreach ($P['cards'] as $p => $c) { $s = $c['set'];
		foreach ($s['text'] as $l => $r) if ($r) { $text($p, $l, $r); $W[$p]['text'][$l] = $r + $W[$p]['text'][$l]; }
		if ($s['image'] !== null) { $m->query("UPDATE oc_product SET image={$e($s['image'])} WHERE product_id=" . (int)$p); $W[$p]['image'] = $s['image']; }
		if ($s['images'] !== null) $W[$p]['images'] = $I[$p] = $s['images'];
		if ($s['attrs'] !== null) { $x = array(); foreach ($s['attrs'] as $a => $t) $x[isset($new[$a]) ? $new[$a] : $a] = $t; ksort($x); $W[$p]['attrs'] = $A[$p] = $x; } }
	$attrs($A); $pics($I, false); $N = state($m, $ids, $F); $im = function ($c) { return array_map(function ($i) { return array($i[1], $i[2]); }, $c['images']); };
	foreach ($ids as $p) if ($N[$p]['text'] != $W[$p]['text'] || $N[$p]['image'] !== $W[$p]['image'] || $N[$p]['attrs'] != $W[$p]['attrs'] || $im($N[$p]) != $im($W[$p])) throw new RuntimeException("card $p: the written state differs from the plan");
	$m->commit();
} catch (Throwable $x) { $m->rollback(); exit('rolled back: ' . $x->getMessage() . "\n"); }
echo count($ids), ' cards written and read back, attributes created ', count($new), ", journal $j\n";
