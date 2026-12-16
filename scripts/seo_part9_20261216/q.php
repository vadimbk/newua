<?php
// Read-only: run SQL given as argv[1], print TSV.
require_once '/var/www/ls.radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT);
$db->set_charset('utf8mb4');
$sql = $argv[1];
if (!preg_match('/^\s*(select|show|describe)/i', $sql)) { fwrite(STDERR, "read-only\n"); exit(1); }
$r = $db->query($sql) or die($db->error . "\n");
while ($row = $r->fetch_assoc()) echo implode("\t", array_map(fn($v)=>str_replace(["\n","\r","\t"],' ',(string)$v), $row)), "\n";
