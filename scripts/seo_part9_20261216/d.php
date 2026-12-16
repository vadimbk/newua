<?php
require '/var/www/ls.radio-shop.com.ua/html/config.php';
$db=new mysqli(DB_HOSTNAME,DB_USERNAME,DB_PASSWORD,DB_DATABASE,DB_PORT); $db->set_charset("utf8mb4");
$r=$db->query($argv[1])->fetch_row(); echo html_entity_decode($r[0], ENT_QUOTES, 'UTF-8'),"\n";
