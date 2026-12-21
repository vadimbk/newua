<?php
// Fix "Bystraya dostavkoy" -> "Bystraya dostavka" in RU meta descriptions of the reviewed cards only.
// Usage: lsphp74 fix2.php <ls|prod> [--apply]
$site = $argv[1]; $apply = in_array('--apply', $argv, true);
if (!in_array($site, array('ls', 'prod'), true)) exit("STOP bad site\n");
$root = $site === 'prod' ? '/var/www/radio-shop.com.ua' : '/var/www/ls.radio-shop.com.ua';
require "$root/html/config.php";
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT);
$db->set_charset('utf8mb4');
$old = "\u{0411}\u{044B}\u{0441}\u{0442}\u{0440}\u{0430}\u{044F} \u{0434}\u{043E}\u{0441}\u{0442}\u{0430}\u{0432}\u{043A}\u{043E}\u{0439} ";
$new = "\u{0411}\u{044B}\u{0441}\u{0442}\u{0440}\u{0430}\u{044F} \u{0434}\u{043E}\u{0441}\u{0442}\u{0430}\u{0432}\u{043A}\u{0430} ";
$rows = array();
foreach (file(__DIR__ . "/d_$site.tsv", FILE_IGNORE_NEW_LINES) as $line) {
  $id = (int)explode("\t", $line)[0];
  $v = $db->query("SELECT meta_description FROM oc_product_description WHERE product_id=$id AND language_id=2")->fetch_row()[0];
  if (substr_count($v, $old) !== 1) exit("STOP $id\n");
  $rows[$id] = array($v, str_replace($old, $new, $v));
}
echo "$site " . DB_DATABASE . " cards " . count($rows) . "\n";
if (count($rows) !== 10) exit("STOP count\n");
if (!$apply) exit(0);
$bf = "$root/save/dostavka_meta_before_" . date('Ymd_His') . "_$site.json";
if (!file_put_contents($bf, json_encode($rows, JSON_UNESCAPED_UNICODE))) exit("STOP backup\n");
$db->begin_transaction();
$st = $db->prepare("UPDATE oc_product_description SET meta_description=? WHERE product_id=? AND language_id=2 AND BINARY meta_description=?");
foreach ($rows as $id => $r) {
  $st->bind_param('sis', $r[1], $id, $r[0]); $st->execute();
  if ($st->affected_rows !== 1) { $db->rollback(); exit("ROLLED BACK $id\n"); }
}
$db->commit(); echo "APPLIED, backup $bf\n";
