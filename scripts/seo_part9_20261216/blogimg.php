<?php
// ls only: rewrite absolute prod image URLs in blog descriptions to /image/ (dev front cannot load them otherwise).
require '/var/www/ls.radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
if (DB_DATABASE !== 'ls') die("not ls\n");
$cnt = fn() => $db->query("select count(*) from oc_oct_blogarticle_description where description like '%radio-shop.com.ua/image/%'")->fetch_row()[0];
echo "before: ", $cnt(), "\n";
$db->begin_transaction();
$db->query("update oc_oct_blogarticle_description set description = replace(replace(description, 'https://radio-shop.com.ua/image/', '/image/'), 'http://radio-shop.com.ua/image/', '/image/') where description like '%radio-shop.com.ua/image/%'");
echo "updated rows: ", $db->affected_rows, "\n";
$db->commit();
echo "after: ", $cnt(), "\n";
