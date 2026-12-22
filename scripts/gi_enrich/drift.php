<?php
/**
 * drift.php <config.php> <dump_ls_0.json> <out.json> [exclude pids file]: GI cards whose description, name or attribute rows on the DB
 * differ from the dump taken before the job (edited by someone else since). Those cards are left out of the mass write and listed.
 * Read only. Cards changed by this job's own trial (pids file) are skipped.
 */
require_once __DIR__ . '/../lib/attr_common.php';
$m = db_connect($argv[1], true); $D = json_decode(file_get_contents($argv[2]), true);
$skip = isset($argv[4]) ? array_flip(preg_split('/\s+/', trim(file_get_contents($argv[4])))) : array();
$cur = array();
foreach (rows($m, "SELECT product_id, language_id, name, description FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN (" . implode(',', array_map('intval', array_keys($D))) . ")") as $r) {
    $cur[$r['product_id']]['desc'][$r['language_id']] = $r['description']; $cur[$r['product_id']]['name'][$r['language_id']] = $r['name']; }
foreach (rows($m, "SELECT product_id, attribute_id, language_id, text FROM oc_product_attribute WHERE product_id IN (" . implode(',', array_map('intval', array_keys($D))) . ") ORDER BY product_id, attribute_id, language_id") as $r)
    $cur[$r['product_id']]['attrs'][] = $r['attribute_id'] . '|' . $r['language_id'] . '|' . $r['text'];
$out = array();
foreach ($D as $pid => $d) {
    if (isset($skip[$pid])) continue;
    $c = isset($cur[$pid]) ? $cur[$pid] : array('desc' => array(), 'name' => array(), 'attrs' => array());
    $why = array();
    foreach (array(2, 3) as $l) {
        if ((isset($c['desc'][$l]) ? $c['desc'][$l] : '') !== (isset($d['desc'][$l]) ? $d['desc'][$l] : '')) $why[] = "desc $l";
        if ((isset($c['name'][$l]) ? $c['name'][$l] : '') !== (isset($d['name'][$l]) ? $d['name'][$l] : '')) $why[] = "name $l";
    }
    $old = array(); foreach ($d['attrs'] as $a) $old[] = $a[0] . '|' . $a[1] . '|' . $a[3]; sort($old);
    $now = isset($c['attrs']) ? $c['attrs'] : array(); sort($now);
    if ($old !== $now) $why[] = 'attrs';
    if ($why) $out[$pid] = $why;
}
file_put_contents($argv[3], json_encode($out, JSON_UNESCAPED_UNICODE));
$n = array(); foreach ($out as $w) foreach ($w as $x) $n[$x] = (isset($n[$x]) ? $n[$x] : 0) + 1;
say(count($out) . ' cards changed since the dump: ' . json_encode($n));
