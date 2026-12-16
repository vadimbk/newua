<?php
// ls only: give product 7816073 main image a readable file name. Old file stays (prod still uses it until its own fix).
require '/var/www/ls.radio-shop.com.ua/html/config.php';
if (DB_DATABASE !== 'ls') die("not ls\n");
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$img = '/var/www/ls.radio-shop.com.ua/html/image/';
$row = $db->query("select image from oc_product where product_id=7816073")->fetch_row();
$old = $row[0]; $new = 'catalog/cables/tcom-usb3-am-af-1-8m-blue.png';
echo "old: $old\n";
if (!is_file($img . $old)) die("old file missing\n");
if (!is_file($img . $new)) copy($img . $old, $img . $new);
$db->begin_transaction();
$st = $db->prepare("update oc_product set image=? where product_id=7816073 and image=?"); $st->bind_param('ss', $new, $old); $st->execute();
echo "rows: ", $st->affected_rows, "\n";
$db->commit();
echo "now: ", $db->query("select image from oc_product where product_id=7816073")->fetch_row()[0], "\n";
file_put_contents(__DIR__ . '/rename_img_undo.sql', "update oc_product set image='" . $db->real_escape_string($old) . "' where product_id=7816073;\n");
