<?php
/**
 * Trial of 10 cards (2026-12-21): kit and purpose move from the attributes to the description, RU and UK. lsphp74.
 *   plan|apply --config=<config.php> --save=<dir>          - plan only prints; apply writes in one transaction and keeps a journal
 *   rollback   --config=<config.php> --journal=<file.json> - puts the texts and the attributes back
 * Every edited fragment must occur exactly once in the current text, otherwise nothing is written.
 */
$o = getopt('', array('config:', 'save:', 'journal:'), $i); $mode = isset($argv[$i]) ? $argv[$i] : 'plan';
if (in_array($argv[1], array('plan', 'apply', 'rollback'))) { $mode = $argv[1]; foreach ($argv as $a) if (preg_match('/^--(\w+)=(.*)$/', $a, $x)) $o[$x[1]] = $x[2]; }
require $o['config'];
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$ATTR = '271,240,3824';

function put($m, $id, $l, $t) { $s = $m->prepare('UPDATE oc_product_description SET description=? WHERE product_id=? AND language_id=?'); $s->bind_param('sii', $t, $id, $l); $s->execute(); }

if ($mode == 'rollback') {
	$m->begin_transaction();
	foreach (json_decode(file_get_contents($o['journal']), true) as $id => $c) {
		foreach ($c['desc'] as $l => $t) put($m, $id, $l, $t);
		foreach ($c['attrs'] as $a) { $s = $m->prepare('REPLACE INTO oc_product_attribute SET product_id=?, attribute_id=?, language_id=?, text=?'); $s->bind_param('iiis', $id, $a['attribute_id'], $a['language_id'], $a['text']); $s->execute(); }
	}
	$m->commit(); exit("rolled back\n");
}

$H = array(2 => array('Назначение', 'Комплектация'), 3 => array('Призначення', 'Комплектація'));
$C = require __DIR__ . '/trial_cards.php'; $old = array(); $new = array(); $bad = 0;
foreach ($C as $id => $c) foreach (array(2, 3) as $l) {
	$t = $m->query("SELECT description FROM oc_product_description WHERE product_id=$id AND language_id=$l")->fetch_row()[0];
	$old[$id]['desc'][$l] = $t; $x = html_entity_decode($t, ENT_COMPAT, 'UTF-8');
	foreach ($c[$l]['edit'] as $f => $r) { if (substr_count($x, $f) != 1) { echo "BAD $id/$l: ", $f, "\n"; $bad++; } $x = str_replace($f, $r, $x); }
	$h = $c['h']; $x = rtrim($x) . "\n<$h>{$H[$l][0]}</$h>\n<p>{$c[$l]['use']}</p>";
	if (!empty($c[$l]['kit'])) $x .= "\n<$h>{$H[$l][1]}</$h>\n<ul>\n<li>" . implode("</li>\n<li>", $c[$l]['kit']) . "</li>\n</ul>";
	if (htmlspecialchars(html_entity_decode($t, ENT_COMPAT, 'UTF-8'), ENT_COMPAT, 'UTF-8') !== $t) echo "note $id/$l: stored form differs from htmlspecialchars\n";
	$new[$id][$l] = htmlspecialchars($x, ENT_COMPAT, 'UTF-8'); if ($mode == 'plan') echo "\n## $id/$l\n$x\n";
}
foreach ($C as $id => $c) $old[$id]['attrs'] = $m->query("SELECT attribute_id, language_id, text FROM oc_product_attribute WHERE product_id=$id AND attribute_id IN ($ATTR)")->fetch_all(MYSQLI_ASSOC);
if ($bad) exit("nothing written, bad fragments: $bad\n");
if ($mode != 'apply') exit;
$j = $o['save'] . '/before_' . DB_DATABASE . '_' . date('Ymd_His') . '.json';
if (!file_put_contents($j, json_encode($old, JSON_UNESCAPED_UNICODE))) exit("no journal, stop\n");
$m->begin_transaction(); $n = 0;
foreach ($new as $id => $d) { foreach ($d as $l => $t) put($m, $id, $l, $t); $m->query("DELETE FROM oc_product_attribute WHERE product_id=$id AND attribute_id IN ($ATTR)"); $n += $m->affected_rows; }
$m->commit(); echo count($new), " cards, attribute rows deleted $n, journal $j\n";
