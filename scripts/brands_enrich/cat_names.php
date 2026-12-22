<?php
/** cat_names.php --config=<config.php> --ids=<file, one pid per line> --out=<json>: read only.
 * pid -> attribute name pairs [RU, UK, cards] used by enabled cards of the card's categories, most used first (top 80). */
$o = array(); foreach (array_slice($argv, 1) as $a) if (preg_match('/^--([a-z-]+)=(.*)$/', $a, $m)) $o[$m[1]] = $m[2];
require $o['config'];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$ids = array_filter(array_map('intval', file($o['ids'])));
$out = array(); $cache = array();
foreach ($ids as $pid) {
    $cats = array(); $q = $m->query("SELECT category_id FROM oc_product_to_category WHERE product_id = $pid");
    while ($r = $q->fetch_row()) $cats[] = (int)$r[0];
    sort($cats); $k = implode(',', $cats);
    if (!$k) { $out[$pid] = array(); continue; }
    if (!isset($cache[$k])) {
        $res = array();
        $q = $m->query("SELECT r.name rn, u.name un, COUNT(DISTINCT a.product_id) n FROM oc_product_to_category pc JOIN oc_product p ON p.product_id = pc.product_id AND p.status = 1
            JOIN oc_product_attribute a ON a.product_id = pc.product_id AND a.language_id = 2
            JOIN oc_attribute_description r ON r.attribute_id = a.attribute_id AND r.language_id = 2 JOIN oc_attribute_description u ON u.attribute_id = a.attribute_id AND u.language_id = 3
            WHERE pc.category_id IN ($k) GROUP BY a.attribute_id ORDER BY n DESC LIMIT 80");
        while ($r = $q->fetch_assoc()) $res[] = array($r['rn'], $r['un'], (int)$r['n']);
        $cache[$k] = $res;
    }
    $out[$pid] = $cache[$k];
}
file_put_contents($o['out'], json_encode($out, JSON_UNESCAPED_UNICODE)); echo count($out), " cards\n";
