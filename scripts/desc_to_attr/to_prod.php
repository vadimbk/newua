<?php
/**
 * Write the plan of threeway.py to prod: descriptions, names of a few cards, attributes by the RU+UK name pair (missing ones are created). lsphp74.
 *   apply    --config=<prod config> --plan=<plan.json> --state=<prod.json> --journal=<file> [--dry-run]   stops when a card differs from --state
 *   rollback --config=<prod config> --journal=<file>
 * One transaction, everything is read back before COMMIT. Prices, URLs, photos and categories are not touched.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
ini_set('memory_limit', '1024M');
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $m = db_connect(need($o, 'config')); $jf = need($o, 'journal');
function st($m, $in) { $S = array();
    foreach (rows($m, "SELECT product_id p, language_id l, name, meta_title, description d FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN ($in)") as $r) $S[$r['p']]['d'][$r['l']] = array($r['name'], $r['meta_title'], $r['d']);
    foreach (rows($m, "SELECT product_id p, attribute_id a, language_id l, text FROM oc_product_attribute WHERE product_id IN ($in)") as $r) $S[$r['p']]['a'][$r['a']][$r['l']] = $r['text'];
    return $S; }
function put_attrs($m, $p, $A) { $v = array(); foreach ($A as $a => $t) foreach ($t as $l => $x) $v[] = "($p," . (int)$a . ',' . (int)$l . ',' . e($m, $x) . ')'; if ($v) q($m, 'INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ' . implode(',', $v)); }
q($m, 'START TRANSACTION');
try {
    if ($cmd === 'rollback') { $J = json_decode((string)file_get_contents($jf), true); if (!$J || $J['db'] !== $m->db_name) throw new RuntimeException('journal of another DB');
        foreach ($J['cards'] as $p => $c) { $p = (int)$p; foreach ($c['d'] as $l => $d) q($m, 'UPDATE oc_product_description SET name=' . e($m, $d[0]) . ', meta_title=' . e($m, $d[1]) . ', description=' . e($m, $d[2]) . " WHERE product_id=$p AND language_id=" . (int)$l);
            q($m, "DELETE FROM oc_product_attribute WHERE product_id=$p"); put_attrs($m, $p, isset($c['a']) ? $c['a'] : array()); }
        q($m, 'COMMIT'); say(count($J['cards']) . ' cards rolled back'); exit; }
    if ($cmd !== 'apply' || $m->db_name === 'ls') throw new RuntimeException('apply | rollback, prod only'); if (is_file($jf)) throw new RuntimeException('journal exists');
    $P = json_decode(file_get_contents(need($o, 'plan')), true); $S0 = json_decode(file_get_contents(need($o, 'state')), true)['cards']; $in = implode(',', array_map('intval', array_keys($P)));
    $B = st($m, $in); foreach ($P as $p => $c) if ($B[$p] != $S0[$p]) throw new RuntimeException("card $p changed since the plan");
    $ix = array(); $gr = array(); foreach (rows($m, 'SELECT r.attribute_id id, r.name ru, u.name uk, (SELECT COUNT(*) FROM oc_product_attribute x WHERE x.attribute_id=r.attribute_id) n FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2 ORDER BY n DESC, id') as $r) { $k = attr_pair_key($r['ru'], $r['uk']); if (!isset($ix[$k])) $ix[$k] = (int)$r['id']; $gr[$k][(int)$r['id']] = 1; }
    $new = 0; $n = array('texts' => 0, 'names' => 0, 'attrs' => 0, 'deleted' => 0); $W = array();
    foreach ($P as $p => $c) { $x = $B[$p]; $p = (int)$p;
        foreach ($c['desc'] as $l => $h) { $x['d'][$l][2] = $h; $n['texts']++; }
        foreach ($c['name'] as $l => $f) foreach ($f as $k => $v) { $x['d'][$l][$k === 'name' ? 0 : 1] = $v; $n['names']++; }
        foreach ($c['delete'] as $a) { unset($x['a'][$a[0]]); $n['deleted']++; }
        foreach ($c['set'] as $a) { $k = attr_pair_key($a[1], $a[2]); $id = 0; if (isset($gr[$k])) { foreach ($gr[$k] as $i => $q1) if (isset($x['a'][$i])) $id = $i; if (!$id) $id = isset($gr[$k][(int)$a[0]]) ? (int)$a[0] : $ix[$k]; }
            if (!$id) { $id = attr_create($m, $a[1], $a[2]); $ix[$k] = $id; $gr[$k][$id] = 1; $new++; } $x['a'][$id] = $a[3]; $n['attrs']++; }
        foreach ($x['d'] as $l => $d) if ($d !== $B[$p]['d'][$l]) q($m, 'UPDATE oc_product_description SET name=' . e($m, $d[0]) . ', meta_title=' . e($m, $d[1]) . ', description=' . e($m, $d[2]) . " WHERE product_id=$p AND language_id=" . (int)$l);
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$p"); put_attrs($m, $p, isset($x['a']) ? $x['a'] : array()); $W[$p] = $x; }
    $R = st($m, $in); foreach ($W as $p => $x) if ($R[$p] != $x) throw new RuntimeException("card $p differs after the write");
    say($m->db_name . ' ' . count($W) . ' cards ' . json_encode($n) . ", new attributes $new");
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run, rolled back'); exit; }
    if (!file_put_contents($jf, json_encode(array('db' => $m->db_name, 'cards' => array_intersect_key($B, $W)), JSON_UNESCAPED_UNICODE))) throw new RuntimeException('no journal'); q($m, 'COMMIT'); say("committed, journal $jf");
    foreach (array_chunk(array_keys($W), 200) as $k) q($m, 'UPDATE oc_product SET date_modified=NOW() WHERE product_id IN (' . implode(',', $k) . ')'); // outside: the price import updates oc_product all the time
} catch (Exception $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
