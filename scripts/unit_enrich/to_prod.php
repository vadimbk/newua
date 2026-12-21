<?php
/**
 * Bring the finished UNI-T cards of ls to prod: descriptions RU+UK, attributes, photos. Names, meta, prices, URLs and categories are not
 * touched. lsphp74.
 *   plan     --from=<ls config> --config=<prod config> --save=<dir>   read only: plan_to_<db>.json
 *   apply    --config=<prod config> --save=<dir>                      stops when a card changed since the plan; journal before_<db>_*.json
 *   rollback --config=<prod config> --journal=<file>
 * Attributes are matched by the RU+UK name pair (the same id first), missing ones are created. Photo files must be copied before apply.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
function state($m) {
    $S = array();
    foreach (rows($m, "SELECT p.product_id, p.image FROM oc_product p JOIN oc_manufacturer x ON x.manufacturer_id=p.manufacturer_id WHERE x.name='UNI-T'") as $r) $S[$r['product_id']] = array('image' => $r['image'], 'desc' => array(), 'attrs' => array(), 'images' => array());
    $in = implode(',', array_keys($S));
    foreach (rows($m, "SELECT product_id p, language_id l, description d FROM oc_product_description WHERE product_id IN ($in) ORDER BY product_id, language_id") as $r) $S[$r['p']]['desc'][$r['l']] = $r['d'];
    foreach (rows($m, "SELECT product_id p, attribute_id a, language_id l, text t FROM oc_product_attribute WHERE product_id IN ($in) ORDER BY product_id, attribute_id, language_id") as $r) $S[$r['p']]['attrs'][$r['a']][$r['l']] = $r['t'];
    foreach (rows($m, "SELECT product_image_id id, product_id p, image i, sort_order s FROM oc_product_image WHERE product_id IN ($in) ORDER BY product_id, sort_order, product_image_id") as $r) $S[$r['p']]['images'][] = array((int)$r['id'], $r['i'], (int)$r['s']);
    return $S;
}
function names($m) { $N = array(); foreach (rows($m, "SELECT d.attribute_id a, d.language_id l, d.name n FROM oc_attribute_description d JOIN oc_attribute USING(attribute_id) WHERE d.language_id IN (2,3)") as $r) $N[$r['a']][$r['l']] = html_entity_decode($r['n'], ENT_QUOTES, 'UTF-8'); return $N; }
function pics($c) { return array_map(function ($r) { return array($r[1], $r[2]); }, $c['images']); }
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $m = db_connect(need($o, 'config'), $cmd === 'plan');
$put = function ($pid, $c, $new) use ($m) { // write one card state
    $pid = (int)$pid; q($m, "UPDATE oc_product SET image=" . e($m, $c['image']) . " WHERE product_id=$pid");
    foreach ($c['desc'] as $l => $d) q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=$pid AND language_id=" . (int)$l);
    q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid"); $v = array();
    foreach ($c['attrs'] as $a => $t) { $a = isset($new[$a]) ? $new[$a] : $a; if (!is_numeric($a)) throw new RuntimeException("attribute $a"); foreach ($t as $l => $x) $v[] = "($pid," . (int)$a . "," . (int)$l . "," . e($m, $x) . ")"; }
    if ($v) q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES " . implode(',', $v));
    q($m, "DELETE FROM oc_product_image WHERE product_id=$pid"); $v = array();
    foreach ($c['images'] as $r) $v[] = '(' . ($r[0] ? (int)$r[0] : 'NULL') . ",$pid," . e($m, $r[1]) . ',' . (int)$r[2] . ')';
    if ($v) q($m, "INSERT INTO oc_product_image (product_image_id, product_id, image, sort_order) VALUES " . implode(',', $v));
};
if ($cmd === 'rollback') { $J = json_decode(file_get_contents(need($o, 'journal')), true) or fail('journal'); q($m, 'START TRANSACTION'); foreach ($J as $p => $c) $put($p, $c, array()); q($m, 'COMMIT'); say('rolled back ' . count($J)); exit; }
$dir = need($o, 'save');
if ($cmd === 'plan') {
    $f = db_connect(need($o, 'from'), true); if ($f->db_name !== 'ls' || $m->db_name === 'ls') fail('direction');
    $A = state($f); $B = state($m); $NA = names($f); $NB = names($m); if (array_diff_key($A, $B) || array_diff_key($B, $A)) fail('different sets of cards');
    $used = array(); foreach (rows($m, "SELECT attribute_id a, COUNT(*) c FROM oc_product_attribute GROUP BY attribute_id") as $r) $used[$r['a']] = $r['c'];
    $idx = array(); foreach ($NB as $a => $n) if (isset($n[2], $n[3])) { $k = attr_pair_key($n[2], $n[3]); if (!isset($idx[$k]) || (isset($used[$a]) ? $used[$a] : 0) > (isset($used[$idx[$k]]) ? $used[$idx[$k]] : 0)) $idx[$k] = $a; }
    $map = array(); $new = array(); $plan = array(); $n = array('cards' => 0, 'desc' => 0, 'attrs' => 0, 'main' => 0, 'photos' => 0, 'files' => 0); $files = array(); $moved = 0;
    $root = dirname($o['config']) . '/image/'; $src = dirname($o['from']) . '/image/';
    foreach ($A as $p => $a) {
        $t = array('image' => $a['image'], 'desc' => $a['desc'], 'attrs' => array(), 'images' => array()); $b = $B[$p];
        foreach ($a['attrs'] as $id => $x) {
            if (!isset($map[$id])) { if (!isset($NA[$id][2], $NA[$id][3])) fail("attribute $id has no pair"); $k = attr_pair_key($NA[$id][2], $NA[$id][3]);
                if (isset($NB[$id][2], $NB[$id][3]) && attr_pair_key($NB[$id][2], $NB[$id][3]) === $k) $map[$id] = $id; elseif (isset($idx[$k])) { $map[$id] = $idx[$k]; $moved++; } else { $map[$id] = "new$id"; $new["new$id"] = $NA[$id]; } }
            if (isset($t['attrs'][$map[$id]])) fail("card $p: two attributes became one: {$NA[$id][2]}"); if (count($x) !== 2 || trim($x[2]) === '' || trim($x[3]) === '') fail("card $p: {$NA[$id][2]} one language"); $t['attrs'][$map[$id]] = $x; }
        ksort($t['attrs']); $ids = array(); foreach ($b['images'] as $r) $ids[$r[1]][] = $r[0];
        foreach ($a['images'] as $r) $t['images'][] = array(isset($ids[$r[1]]) && $ids[$r[1]] ? array_shift($ids[$r[1]]) : 0, $r[1], $r[2]);
        foreach (array_merge(array($a['image']), array_column($a['images'], 1)) as $i) { $i = html_entity_decode($i, ENT_QUOTES, 'UTF-8'); if ($i !== '' && !is_file($root . $i)) { if (!is_file($src . $i)) { say("card $p: no file on ls either: $i"); continue; } $files[$i] = 1; } }
        $bt = $b['attrs']; ksort($bt); $w = array('desc' => $t['desc'] != $b['desc'], 'attrs' => $t['attrs'] != $bt, 'main' => $t['image'] !== $b['image'], 'photos' => pics($t) != pics($b)); if (!array_filter($w)) continue;
        $n['cards']++; foreach ($w as $k => $y) $n[$k] += $y ? 1 : 0; $plan[$p] = array('before' => $b, 'after' => $t);
    }
    $n['files'] = count($files); file_put_contents("$dir/plan_to_{$m->db_name}.json", json_encode(array('db' => $m->db_name, 'new' => $new, 'cards' => $plan), JSON_UNESCAPED_UNICODE)) or fail('plan'); file_put_contents("$dir/files_to_copy.txt", implode("\n", array_keys($files)) . "\n");
    say("$m->db_name: " . json_encode($n) . ", attributes used " . count($map) . ", other id on prod $moved, to create " . count($new)); foreach ($new as $x) say("  new: $x[2] / $x[3]"); exit;
}
if ($cmd !== 'apply') fail('plan | apply | rollback');
$P = json_decode(file_get_contents("$dir/plan_to_{$m->db_name}.json"), true); if (!$P || $P['db'] !== $m->db_name) fail('no plan'); $root = dirname($o['config']) . '/image/';
foreach (file("$dir/files_to_copy.txt", FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $i) if (!is_file($root . $i)) fail("photo not copied: $i");
q($m, 'START TRANSACTION');
try {
    $S = state($m); $J = array(); foreach ($P['cards'] as $p => $c) { if ($S[$p] != $c['before']) throw new RuntimeException("card $p changed after the plan"); $J[$p] = $S[$p]; }
    $jf = "$dir/before_{$m->db_name}_" . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal');
    $new = array(); foreach ($P['new'] as $k => $x) $new[$k] = attr_create($m, $x[2], $x[3]); foreach ($P['cards'] as $p => $c) $put($p, $c['after'], $new);
    $S = state($m); foreach ($P['cards'] as $p => $c) { $w = array(); foreach ($c['after']['attrs'] as $a => $t) $w[isset($new[$a]) ? $new[$a] : $a] = $t; ksort($w); $g = $S[$p]['attrs']; ksort($g); if ($g != $w || $S[$p]['desc'] != $c['after']['desc'] || pics($S[$p]) != pics($c['after']) || $S[$p]['image'] !== $c['after']['image']) throw new RuntimeException("card $p: written state differs"); }
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say("$m->db_name: " . count($P['cards']) . " cards written and re-read, " . count($new) . " attributes created, journal $jf");
