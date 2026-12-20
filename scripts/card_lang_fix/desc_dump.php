<?php
/**
 * Prints the RU and UK product texts as JSON lines: all columns of product_description plus st (status) and upc. Read only.
 * Input for desc_plan.py. Usage: lsphp74 desc_dump.php <site root> > dump.jsonl
 */
if (empty($argv[1])) { fwrite(STDERR, "usage: desc_dump.php <site root>\n"); exit(2); }
require rtrim($argv[1], '/') . '/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8mb4');
$sql = "SELECT d.*, p.status st, p.upc FROM " . DB_PREFIX . "product_description d JOIN " . DB_PREFIX . "product p USING (product_id) WHERE language_id IN (2, 3) ORDER BY product_id, language_id";
foreach ($db->query($sql, MYSQLI_USE_RESULT) as $row) { echo json_encode($row, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE), "\n"; }
