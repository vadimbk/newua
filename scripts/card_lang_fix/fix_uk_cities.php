<?php
/**
 * SeoFormulas OCMOD (oc_modification): misspelled Ukrainian city names in the title/description lists.
 * Fixes the module XML and the live OCMOD cache copy of common/header.php (no marketplace Refresh needed).
 *
 * Usage: lsphp74 fix_uk_cities.php --root=/var/www/ls.radio-shop.com.ua [--apply]
 */
$o = getopt('', array('root:', 'apply'));
if (empty($o['root'])) { fwrite(STDERR, "usage: --root=<site root> [--apply]\n"); exit(2); }
$root = rtrim($o['root'], '/');
require $root . '/html/config.php';

$map = array("'Харькові'" => "'Харкові'", "'Харьків'" => "'Харків'", "'Винниці'" => "'Вінниці'");
$file = $root . '/storage/modification/catalog/controller/common/header.php';

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');
$rows = $db->query("SELECT modification_id, xml FROM " . DB_PREFIX . "modification WHERE name = 'SeoFormulas'")->fetch_all(MYSQLI_ASSOC);
if (count($rows) !== 1) { fwrite(STDERR, "expected one SeoFormulas row\n"); exit(1); }
$xml = $rows[0]['xml'];
$id = (int)$rows[0]['modification_id'];
$src = file_get_contents($file);
$left = 0;
foreach ($map as $old => $new) {
    $a = substr_count($xml, $old);
    $b = substr_count($src, $old);
    $left += $a + $b;
    echo DB_DATABASE, " $old: xml $a, file $b; $new: xml ", substr_count($xml, $new), ", file ", substr_count($src, $new), "\n";
    if ($a > 1 || $b > 1) { fwrite(STDERR, "unexpected count\n"); exit(1); }
}
if (!isset($o['apply']) || !$left) { exit(0); }

$dir = '/var/www/radio-shop.com.ua/save/uk_cities_' . DB_DATABASE . '_' . date('Ymd_His') . '_' . getmypid();
if (!mkdir($dir, 0770)) { exit(1); }
if (file_put_contents($dir . '/oc_modification_' . $id . '.xml', $xml) !== strlen($xml)
    || file_put_contents($dir . '/header.php', $src) !== strlen($src)) { fwrite(STDERR, "backup failed\n"); exit(1); }

$fixed = strtr($xml, $map);
$st = $db->prepare("UPDATE " . DB_PREFIX . "modification SET xml = ? WHERE modification_id = ?");
$st->bind_param('si', $fixed, $id);
if (!$st->execute()) { fwrite(STDERR, $db->error . "\n"); exit(1); }
$back = $db->query("SELECT xml FROM " . DB_PREFIX . "modification WHERE modification_id = $id")->fetch_row()[0];
if ($back !== $fixed) { fwrite(STDERR, "xml read-back differs\n"); exit(1); }
file_put_contents($file, strtr($src, $map));
echo "applied, backup $dir\n";
