<?php
// Attribute dictionaries for build.py: lsphp74 attr_dict.php <config.php> <work dir>
//   attr_ids.json   attribute_id -> [RU name, UK name]
//   attr_names.json [[RU name, UK name], ...] most used first
require $argv[1];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$ids = array(); $names = array();
$q = $m->query("SELECT r.attribute_id id, r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3
    LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=r.attribute_id WHERE r.language_id=2 ORDER BY COALESCE(c.n,0) DESC, r.attribute_id");
while ($r = $q->fetch_assoc()) { $ru = html_entity_decode($r['ru'], ENT_QUOTES, 'UTF-8'); $uk = html_entity_decode($r['uk'], ENT_QUOTES, 'UTF-8'); $ids[$r['id']] = array($ru, $uk); $names[] = array($ru, $uk); }
file_put_contents("$argv[2]/attr_ids.json", json_encode($ids, JSON_UNESCAPED_UNICODE));
file_put_contents("$argv[2]/attr_names.json", json_encode($names, JSON_UNESCAPED_UNICODE));
echo count($ids), " attributes\n";
