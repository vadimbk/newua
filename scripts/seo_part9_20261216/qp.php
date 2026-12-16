<?php
// Read-only query against PROD DB (radioshop). Session forced READ ONLY; only SELECT/SHOW/DESCRIBE allowed.
require_once '/var/www/radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT);
$db->set_charset('utf8mb4');
$db->query('SET SESSION TRANSACTION READ ONLY');
$sql = $argv[1];
if (!preg_match('/^\s*(select|show|describe)/i', $sql)) { fwrite(STDERR, "read-only\n"); exit(1); }
$r = $db->query($sql) or die($db->error . "\n");
while ($row = $r->fetch_assoc()) echo implode("\t", array_map(fn($v)=>str_replace(["\n","\r","\t"],' ',(string)$v), $row)), "\n";
