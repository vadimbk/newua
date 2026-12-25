<?php
// shop.php <config.php> <brand>: read only, cards of a brand as JSON
require $argv[1];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$b = $m->real_escape_string($argv[2]);
$r = $m->query("SELECT p.product_id, b.name brand, p.mpn, p.isbn, p.upc, p.status, p.quantity, d.name FROM oc_product p JOIN oc_manufacturer b ON b.manufacturer_id=p.manufacturer_id JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=3 WHERE b.name='$b' ORDER BY p.product_id");
if (!$r) { fwrite(fopen('php://stderr', 'w'), $m->error . "\n"); exit(1); }
echo json_encode($r->fetch_all(MYSQLI_ASSOC), JSON_UNESCAPED_UNICODE);
