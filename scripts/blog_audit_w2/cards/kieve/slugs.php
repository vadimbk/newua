<?php
// Usage: php slugs.php <config.php> <ids tsv> ; RU and UK slugs of the listed products
require $argv[1];
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $db->set_charset('utf8mb4');
foreach (file($argv[2]) as $l) { $id = (int)$l; $r = $db->query("SELECT DISTINCT keyword FROM oc_seo_url WHERE query='product_id=$id' AND keyword<>''"); while ($x = $r->fetch_row()) echo $x[0], "\n"; }
