<?php
// Export the product fields used by build.py as JSON lines.
// Usage: lsphp74 scripts/gtin_mpn/export.php --db=ls|prod > out.jsonl
$opt = getopt('', ['db:']);
$db = $opt['db'] ?? 'ls';
$cfg = $db === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php';
$s = file_get_contents($cfg);
preg_match_all("/define\('(DB_\w+)',\s*'([^']*)'/", $s, $mm);
$d = array_combine($mm[1], $mm[2]);
$m = new mysqli($d['DB_HOSTNAME'], $d['DB_USERNAME'], $d['DB_PASSWORD'], $d['DB_DATABASE'], (int)($d['DB_PORT'] ?? 3306));
$m->set_charset('utf8mb4');
$sql = "SELECT p.product_id, p.status, p.upc, p.ean, p.mpn, p.isbn, COALESCE(mf.name, '') AS brand,
          COALESCE(d2.name, '') AS name_ru, COALESCE(d3.name, '') AS name_uk
        FROM " . $d['DB_PREFIX'] . "product p
        LEFT JOIN " . $d['DB_PREFIX'] . "manufacturer mf ON mf.manufacturer_id = p.manufacturer_id
        LEFT JOIN " . $d['DB_PREFIX'] . "product_description d2 ON d2.product_id = p.product_id AND d2.language_id = 2
        LEFT JOIN " . $d['DB_PREFIX'] . "product_description d3 ON d3.product_id = p.product_id AND d3.language_id = 3
        ORDER BY p.product_id";
$r = $m->query($sql, MYSQLI_USE_RESULT);
while ($row = $r->fetch_assoc()) {
    echo json_encode($row, JSON_UNESCAPED_UNICODE), "\n";
}
