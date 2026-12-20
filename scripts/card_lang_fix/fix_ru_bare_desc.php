<?php
/**
 * SeoFormulas OCMOD (module XML and live OCMOD cache): a stored description that only repeats the category name is replaced by the formula on
 * Russian pages too (until now on Ukrainian pages only, see fix_seo_formulas.php). Also "в в Киеве" in the RU title of category 450.
 * Idempotent, one backup file. Usage: lsphp74 fix_ru_bare_desc.php <site root> [--apply]
 */
$root = rtrim($argv[1] ?? '', '/'); $apply = in_array('--apply', $argv, true);
if (!is_file("$root/html/config.php")) { fwrite(STDERR, "usage: fix_ru_bare_desc.php <site root> [--apply]\n"); exit(2); }
require "$root/html/config.php";
const OLD = '$this->config->get(\'config_language_id\') == 3 && isset($categoryInfo[\'name\']) && mb_strtolower(trim($defaultDescription))';
const NEW_ = 'isset($categoryInfo[\'name\']) && mb_strtolower(trim($defaultDescription))';
const OLD_C = '// UK: a bare category name is not a description'; const NEW_C = '// a bare category name is not a description';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $db->set_charset('utf8');
$rows = $db->query("SELECT modification_id, xml FROM " . DB_PREFIX . "modification WHERE name = 'SeoFormulas'")->fetch_all(MYSQLI_ASSOC);
$file = "$root/storage/modification/catalog/controller/common/header.php";
$title = $db->query("SELECT meta_title FROM " . DB_PREFIX . "category_description WHERE category_id = 450 AND language_id = 2")->fetch_row()[0];
if (count($rows) !== 1 || !is_file($file) || !$title) { fwrite(STDERR, "unexpected data\n"); exit(1); }
$src = array('xml' => $rows[0]['xml'], 'header' => file_get_contents($file), 'title' => $title); $dst = array();
foreach (array('xml', 'header') as $k) {
    $dst[$k] = str_replace(array(OLD, OLD_C), array(NEW_, NEW_C), $src[$k], $n);
    if (!($n === 2 || $n === 0 && substr_count($src[$k], NEW_C) === 1)) { fwrite(STDERR, "$k: $n replacements\n"); exit(1); }
    echo DB_DATABASE, " $k: $n replacements\n";
}
$dst['title'] = str_replace(' в в Киеве', ' в Киеве', $title); echo "title: {$dst['title']}\n";
if ($dst === $src) { echo "nothing to do\n"; exit(0); }
if (!$apply) { exit(0); }
$b = '/var/www/radio-shop.com.ua/save/ru_bare_desc_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; $json = json_encode($src, JSON_UNESCAPED_UNICODE);
if (!$json || file_put_contents($b, $json) !== strlen($json)) { fwrite(STDERR, "backup failed\n"); exit(1); }
$tmp = "$file.tmp"; file_put_contents($tmp, $dst['header']); exec(PHP_BINARY . ' -l ' . escapeshellarg($tmp), $out, $rc); unlink($tmp);
if ($rc) { fwrite(STDERR, "php -l failed\n"); exit(1); }
$id = (int)$rows[0]['modification_id']; $db->begin_transaction();
$st = $db->prepare("UPDATE " . DB_PREFIX . "modification SET xml = ? WHERE modification_id = ?"); $st->bind_param('si', $dst['xml'], $id); $ok = $st->execute();
$st = $db->prepare("UPDATE " . DB_PREFIX . "category_description SET meta_title = ? WHERE category_id = 450 AND language_id = 2"); $st->bind_param('s', $dst['title']); $ok = $st->execute() && $ok;
if (!$ok || $db->query("SELECT xml FROM " . DB_PREFIX . "modification WHERE modification_id = $id")->fetch_row()[0] !== $dst['xml']) { $db->rollback(); fwrite(STDERR, "rolled back\n"); exit(1); }
$db->commit(); file_put_contents($file, $dst['header']);
echo "applied, backup $b\n";
