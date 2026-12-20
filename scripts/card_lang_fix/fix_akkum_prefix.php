<?php
/**
 * SeoFormulas OCMOD (oc_modification): the prefix before the H1 of the cordless subcategories was
 * hardcoded in Russian and leaked into the Ukrainian title/description. Makes it language dependent
 * in the module XML and in the live OCMOD cache (no marketplace Refresh needed).
 *
 * Usage: lsphp74 fix_akkum_prefix.php --root=/var/www/ls.radio-shop.com.ua [--apply]
 */
$o = getopt('', array('root:', 'apply'));
if (empty($o['root'])) { fwrite(STDERR, "usage: --root=<site root> [--apply]\n"); exit(2); }
$root = rtrim($o['root'], '/');
$apply = isset($o['apply']);
require $root . '/html/config.php';

$old = "\$h1 = 'Аккумуляторные ' . \$h1";
$new = "\$h1 = (\$this->config->get('config_language_id') == 3 ? 'Акумуляторні ' : 'Аккумуляторные ') . \$h1";
$files = array(
    $root . '/storage/modification/catalog/controller/common/header.php',
    $root . '/storage/modification/catalog/controller/product/category.php',
);

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');
$rows = $db->query("SELECT modification_id, xml FROM " . DB_PREFIX . "modification WHERE name = 'SeoFormulas'")->fetch_all(MYSQLI_ASSOC);
if (count($rows) !== 1) { fwrite(STDERR, "expected one SeoFormulas row\n"); exit(1); }
$xml = $rows[0]['xml'];
$id = (int)$rows[0]['modification_id'];
echo DB_DATABASE, " xml: ", substr_count($xml, $old), " old, ", substr_count($xml, $new), " new\n";
$todo = array();
foreach ($files as $f) {
    $s = file_get_contents($f);
    $n = substr_count($s, $old);
    echo "$f: $n old, ", substr_count($s, $new), " new\n";
    if ($n > 1) { fwrite(STDERR, "unexpected count\n"); exit(1); }
    if ($n) { $todo[$f] = $s; }
}
if (!$apply) { exit(0); }

$dir = '/var/www/radio-shop.com.ua/save/akkum_prefix_' . DB_DATABASE . '_' . date('Ymd_His') . '_' . getmypid();
if (!mkdir($dir, 0770)) { exit(1); }
file_put_contents($dir . '/oc_modification_' . $id . '.xml', $xml);
foreach ($todo as $f => $s) { file_put_contents($dir . '/' . basename($f), $s); }

if (substr_count($xml, $old)) {
    $fixed = str_replace($old, $new, $xml);
    $st = $db->prepare("UPDATE " . DB_PREFIX . "modification SET xml = ? WHERE modification_id = ?");
    $st->bind_param('si', $fixed, $id);
    if (!$st->execute()) { fwrite(STDERR, $db->error . "\n"); exit(1); }
    $back = $db->query("SELECT xml FROM " . DB_PREFIX . "modification WHERE modification_id = $id")->fetch_row()[0];
    if ($back !== $fixed) { fwrite(STDERR, "xml read-back differs\n"); exit(1); }
}
foreach ($todo as $f => $s) { file_put_contents($f, str_replace($old, $new, $s)); }
echo "applied, backup $dir\n";
