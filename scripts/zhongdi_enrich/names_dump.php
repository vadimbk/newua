<?php
/** names_dump.php <config.php> <ids, comma separated>: names, meta and tags of the cards, JSON to stdout. Read only. lsphp74 */
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$ids = implode(',', array_map('intval', explode(',', $argv[2]))); $o = array();
foreach ($m->query("SELECT * FROM oc_product_description WHERE product_id IN ($ids) ORDER BY product_id, language_id") as $r) { unset($r['description']); $o[$r['product_id']][$r['language_id']] = $r; }
echo json_encode($o, JSON_UNESCAPED_UNICODE);
