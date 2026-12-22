<?php
/** attr_names.php <config.php> <out json>: [[RU name, UK name]] of every attribute, the most used first (build.py names UK lines). lsphp74. */
require_once __DIR__ . '/../lib/attr_common.php';
$m = db_connect($argv[1], true); $o = array();
foreach (rows($m, "SELECT r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3
                   LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=r.attribute_id
                   WHERE r.language_id=2 ORDER BY COALESCE(c.n,0) DESC") as $r) $o[] = array(oc_plain($r['ru']), oc_plain($r['uk']));
file_put_contents($argv[2], json_encode($o, JSON_UNESCAPED_UNICODE)); echo count($o), "\n";
