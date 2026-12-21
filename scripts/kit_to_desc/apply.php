<?php
/**
 * Kit and purpose from the attributes to the description (content.json of build.py). lsphp74.
 *   plan|apply <config.php> <work dir> <dump.json>  - a card that changed since the dump stops the run; one transaction, journal before_<db>_<time>.json
 *   rollback   <config.php> <journal.json>
 */
ini_set('memory_limit', '3G'); $mode = $argv[1]; require $argv[2]; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$ud = $m->prepare('UPDATE oc_product_description SET description=? WHERE product_id=? AND language_id=?');
$ra = $m->prepare('REPLACE INTO oc_product_attribute SET product_id=?, attribute_id=?, language_id=?, text=?');
if ($mode == 'rollback') {
	$m->begin_transaction(); $n = 0;
	foreach (json_decode(file_get_contents($argv[3]), true) as $p => $c) {
		foreach ($c['desc'] as $l => $t) { $ud->bind_param('sii', $t, $p, $l); $ud->execute(); }
		foreach ($c['added'] as $a) $m->query("DELETE FROM oc_product_attribute WHERE product_id=$p AND attribute_id=" . (int)$a);
		foreach ($c['attrs'] as $a) { $ra->bind_param('iiis', $p, $a[0], $a[1], $a[3]); $ra->execute(); } $n++;
	}
	$m->commit(); exit("$n cards rolled back\n");
}
$C = json_decode(file_get_contents($argv[3] . '/content.json'), true); $D = json_decode(file_get_contents($argv[4]), true); $J = array(); $bad = array();
foreach (array_chunk(array_keys($C), 500) as $ch) {
	$in = implode(',', $ch); $now = array();
	foreach ($m->query("SELECT product_id, language_id, description FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN ($in)") as $r) $now[$r['product_id']]['desc'][$r['language_id']] = $r['description'];
	foreach ($m->query("SELECT product_id, attribute_id, language_id, text FROM oc_product_attribute WHERE product_id IN ($in)") as $r) $now[$r['product_id']]['attrs'][$r['attribute_id'] . '/' . $r['language_id']] = $r['text'];
	foreach ($ch as $p) {
		$ok = isset($now[$p]) && $now[$p]['desc'] == $D[$p]['desc'];
		foreach ($D[$p]['attrs'] as $a) $ok = $ok && isset($now[$p]['attrs'][$a[0] . '/' . $a[1]]) && $now[$p]['attrs'][$a[0] . '/' . $a[1]] === $a[3];
		if (!$ok) { $bad[] = $p; continue; }
		$J[$p] = array('desc' => $D[$p]['desc'], 'attrs' => $D[$p]['attrs'], 'added' => array());
		foreach ($C[$p]['add'] as $k => $a) { $x = isset($now[$p]['attrs'][$a[0] . '/2']) ? $now[$p]['attrs'][$a[0] . '/2'] : null; if ($x === null) $J[$p]['added'][] = $a[0]; elseif (isset($a[3])) unset($C[$p]['add'][$k]); else { $u = $now[$p]['attrs'][$a[0] . '/3']; $J[$p]['attrs'][] = array($a[0], 2, '', $x); $J[$p]['attrs'][] = array($a[0], 3, '', $u); $C[$p]['add'][$k] = array($a[0], $x . '; ' . $a[1], $u . '; ' . $a[2]); } }
	}
}
echo count($J), ' cards to write, changed since the dump: ', count($bad), ' ', implode(',', array_slice($bad, 0, 20)), "\n"; if ($bad) exit("stop, nothing written\n"); if ($mode != 'apply') exit;
$j = $argv[3] . '/before_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; if (!file_put_contents($j, json_encode($J, JSON_UNESCAPED_UNICODE))) exit("no journal, stop\n");
$m->begin_transaction(); $n = 0; $two = 2; $three = 3;
foreach ($C as $p => $c) {
	foreach ($c['desc'] as $l => $t) { $t = htmlspecialchars($t, ENT_COMPAT, 'UTF-8'); if ($t === '') { $m->rollback(); exit("empty text $p\n"); } $ud->bind_param('sii', $t, $p, $l); $ud->execute(); }
	$m->query("DELETE FROM oc_product_attribute WHERE product_id=$p AND attribute_id IN (" . implode(',', array_map('intval', $c['del'])) . ")"); $n += $m->affected_rows;
	foreach ($c['add'] as $a) { $ra->bind_param('iiis', $p, $a[0], $two, $a[1]); $ra->execute(); $ra->bind_param('iiis', $p, $a[0], $three, $a[2]); $ra->execute(); }
}
$m->commit(); echo count($C), " cards written, attribute rows deleted $n, journal $j\n";
