<?php
require '/var/www/ls.radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$out = [];
foreach (["select description d from oc_oct_blogarticle_description", "select description d from oc_category_description"] as $sql) {
    $r = $db->query($sql);
    while ($x = $r->fetch_row()) {
        $h = html_entity_decode($x[0], ENT_QUOTES, 'UTF-8');
        if (preg_match_all('~(?:https?://(?:www\.)?radio-shop\.com\.ua)?/image/([^"\'\s)>]+)~', $h, $m)) foreach ($m[1] as $p) $out[rawurldecode($p)] = 1;
    }
}
echo implode("\n", array_keys($out)), "\n";
