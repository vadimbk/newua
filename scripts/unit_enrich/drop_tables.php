<?php
/** drop_tables.php --config=<config.php> --save=<dir>: the last two spec tables in UNI-T texts (72, 7788865) with their headings; the
 *  values are in the attributes. Journal: tables_<db>.json. lsphp74. */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
$o = opts(); $m = db_connect(need($o, 'config')); $J = array();
foreach (array(72, 7788865) as $p) foreach (rows($m, "SELECT language_id l, description d FROM oc_product_description WHERE product_id=$p AND language_id IN (2,3)") as $r) {
    $h = html_entity_decode($r['d'], ENT_QUOTES, 'UTF-8');
    $n = preg_replace('~<h([1-6])[^>]*>(?:(?!</h\1>).)*(?:Технические характеристики|Технічні характеристики)(?:(?!</h\1>).)*</h\1>\s*(?:<div[^>]*>\s*)?<table.*?</table>\s*(?:</div>\s*)?~su', '', $h, 1, $c);
    if (!$c || strpos($n, '<table') !== false) fail("$p/$r[l]: table not matched");
    if (substr_count($n, '<div') !== substr_count($n, '</div')) fail("$p/$r[l]: div");
    $J[] = array($p, (int)$r['l'], $r['d']); $W[] = array($p, (int)$r['l'], $n); say("$p/$r[l]: " . mb_strlen($h) . ' -> ' . mb_strlen($n));
}
file_put_contents(need($o, 'save') . "/tables_{$m->db_name}.json", json_encode($J, JSON_UNESCAPED_UNICODE)) or fail('journal');
foreach ($W as $w) q($m, "UPDATE oc_product_description SET description=" . e($m, oc($w[2])) . " WHERE product_id=$w[0] AND language_id=$w[1]");
