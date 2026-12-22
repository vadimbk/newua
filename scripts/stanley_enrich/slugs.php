<?php
/** slugs.php <config.php>: read only, "pid TAB language TAB keyword" of the STANLEY cards. lsphp74. */
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$r = $m->query("SELECT p.product_id, s.language_id, s.keyword FROM oc_product p JOIN oc_seo_url s ON s.query = CONCAT('product_id=', p.product_id) AND s.store_id = 0 WHERE p.manufacturer_id = 300");
while ($x = $r->fetch_row()) echo implode("\t", $x), "\n";
