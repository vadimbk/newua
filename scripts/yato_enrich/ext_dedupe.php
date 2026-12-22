<?php
/**
 * ext_dedupe.php --config=<config.php> --save=<dir> [--apply]: attributes of the group "Дополнительные характеристики" whose RU name
 * the shop has already in a visible group (made by toya_enrich.php on 2026-12-22 when the UK name was spelled otherwise:
 * "П'єзозапал" / "П'єзозапалювання"). Their card rows move to the shop's attribute, the empty duplicate goes. lsphp74.
 * Without --apply: prints the pairs. --apply: one transaction, journal <dir>/dedupe_before_<db>_<time>.json (rows and descriptions).
 * A card that has both attributes keeps the shop's one and the duplicate row is listed, not moved.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
array_splice($argv, 1, 0, 'run'); $o = opts(); $m = db_connect(need($o, 'config'), !isset($o['apply'])); $dir = need($o, 'save'); $g = attr_group_ext($m, false);
if (!$g) fail('no group "Дополнительные характеристики"');
$P = rows($m, "SELECT x.attribute_id ext, (SELECT mr.attribute_id FROM oc_attribute_description mr JOIN oc_attribute ma ON ma.attribute_id=mr.attribute_id
        JOIN oc_attribute_group_description gd ON gd.attribute_group_id=ma.attribute_group_id AND gd.language_id=2 AND gd.name<>''
        LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=mr.attribute_id
        WHERE mr.language_id=2 AND mr.name=xr.name AND ma.attribute_group_id<>$g ORDER BY COALESCE(c.n,0) DESC, mr.attribute_id LIMIT 1) main, xr.name ru
    FROM oc_attribute x JOIN oc_attribute_description xr ON xr.attribute_id=x.attribute_id AND xr.language_id=2 WHERE x.attribute_group_id=$g HAVING main IS NOT NULL");
foreach ($P as $p) say("$p[ext] -> $p[main]  $p[ru]");
if (!isset($o['apply'])) { say(count($P) . ' duplicates (plan only)'); exit; }
q($m, 'START TRANSACTION');
try {
    $J = array();
    foreach ($P as $p) { $e = (int)$p['ext']; $J[$e] = array('main' => (int)$p['main'], 'rows' => rows($m, "SELECT * FROM oc_product_attribute WHERE attribute_id=$e"),
        'desc' => rows($m, "SELECT * FROM oc_attribute_description WHERE attribute_id=$e"), 'attr' => rows($m, "SELECT * FROM oc_attribute WHERE attribute_id=$e")); }
    $jf = "$dir/dedupe_before_{$m->db_name}_" . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal');
    $n = 0; $kept = 0;
    foreach ($J as $e => $j) { $mn = $j['main'];
        foreach (array_unique(array_column($j['rows'], 'product_id')) as $pid) { $pid = (int)$pid;
            if (rows($m, "SELECT 1 x FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$mn LIMIT 1")) { say("  $pid has $mn already, duplicate row $e left"); $kept++; continue; }
            q($m, "UPDATE oc_product_attribute SET attribute_id=$mn WHERE product_id=$pid AND attribute_id=$e"); $n++; }
        if (!rows($m, "SELECT 1 x FROM oc_product_attribute WHERE attribute_id=$e LIMIT 1")) { q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$e"); q($m, "DELETE FROM oc_attribute WHERE attribute_id=$e"); }
    }
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say("{$m->db_name}: $n cards moved, $kept left, journal $jf");
