<?php
/**
 * 1. SeoFormulas OCMOD (module XML and live OCMOD cache): on filter pages a description that only repeats "category. filter value" is replaced
 *    by the formula too (a bare category name already is, see fix_ru_bare_desc.php).
 * 2. Broken stored descriptions of categories 257 (first word lost) and 425 (a piece of HTML), RU and UK.
 * Idempotent, one backup file. Usage: lsphp74 fix_filter_bare_desc.php <site root> [--apply]
 */
$root = rtrim($argv[1] ?? '', '/'); $apply = in_array('--apply', $argv, true);
if (!is_file("$root/html/config.php")) { fwrite(STDERR, "usage: fix_filter_bare_desc.php <site root> [--apply]\n"); exit(2); }
require "$root/html/config.php";
const OLD = 'isset($categoryInfo[\'name\']) && mb_strtolower(trim($defaultDescription)) === mb_strtolower(trim($categoryInfo[\'name\'])) ? $description : $defaultDescription; // a bare category name is not a description';
const NEW_ = 'isset($categoryInfo[\'name\']) && in_array(mb_strtolower(trim(str_replace(\':\', \'\', $defaultDescription))), array(mb_strtolower(trim($categoryInfo[\'name\'])), mb_strtolower(trim(str_replace(\':\', \'\', $categoryInfo[\'name\'] . \'. \' . $this->getFiltersDataTitle(true))))), true) ? $description : $defaultDescription; // a bare category name, also with a filter value, is not a description';
const METAS = array(   // [category, language, start of the broken text, new text]
    array(257, 2, 'в Киеве. radio-shop.com.ua:', 'Электроинструменты в Киеве и по всей Украине: цены, отзывы, продажа в интернет-магазине Radio-Shop'),
    array(257, 3, 'у Києві. radio-shop.com.ua:', 'Електроінструменти у Києві та в усій Україні: ціни, відгуки, продаж в інтернет-магазині Radio-Shop'),
    array(425, 2, 'Анемометры - &lt;p style', 'Анемометры: приборы для измерения скорости движения воздуха и газа. Купить в Киеве с доставкой по всей Украине в интернет-магазине Radio-Shop'),
    array(425, 3, 'Анемометри -&lt;p style', 'Анемометри: прилади для вимірювання швидкості руху повітря та газу. Купити у Києві з доставкою по всій Україні в інтернет-магазині Radio-Shop'),
);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $db->set_charset('utf8');
$rows = $db->query("SELECT modification_id, xml FROM " . DB_PREFIX . "modification WHERE name = 'SeoFormulas'")->fetch_all(MYSQLI_ASSOC);
$file = "$root/storage/modification/catalog/controller/common/header.php";
if (count($rows) !== 1 || !is_file($file)) { fwrite(STDERR, "unexpected data\n"); exit(1); }
$src = array('xml' => $rows[0]['xml'], 'header' => file_get_contents($file), 'metas' => array()); $dst = array(); $todo = array();
foreach (array('xml', 'header') as $k) {
    $dst[$k] = str_replace(OLD, NEW_, $src[$k], $n);
    if ($n !== 1 && !($n === 0 && substr_count($src[$k], NEW_) === 1)) { fwrite(STDERR, "$k: $n replacements\n"); exit(1); }
    echo DB_DATABASE, " $k: $n replacements\n";
}
foreach (METAS as $m) {
    $old = $db->query("SELECT meta_description FROM " . DB_PREFIX . "category_description WHERE category_id = {$m[0]} AND language_id = {$m[1]}")->fetch_row()[0];
    if ($old === $m[3]) { continue; }
    if (strpos($old, $m[2]) !== 0) { fwrite(STDERR, "unexpected text {$m[0]}/{$m[1]}: $old\n"); exit(1); }
    $src['metas'][] = array($m[0], $m[1], $old); $todo[] = array($m[0], $m[1], $old, $m[3]); echo "  {$m[0]}/{$m[1]}: {$m[3]}\n";
}
if (!$todo && $dst['xml'] === $src['xml'] && $dst['header'] === $src['header']) { echo "nothing to do\n"; exit(0); }
$tmp = tempnam(sys_get_temp_dir(), 'hdr'); file_put_contents($tmp, $dst['header']); exec(PHP_BINARY . ' -l ' . escapeshellarg($tmp), $out, $rc); unlink($tmp);
if ($rc) { fwrite(STDERR, "php -l failed\n"); exit(1); }
if (!$apply) { exit(0); }
$b = '/var/www/radio-shop.com.ua/save/filter_bare_desc_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; $json = json_encode($src, JSON_UNESCAPED_UNICODE);
if (!$json || file_put_contents($b, $json) !== strlen($json)) { fwrite(STDERR, "backup failed\n"); exit(1); }
$id = (int)$rows[0]['modification_id']; $db->begin_transaction();
$st = $db->prepare("UPDATE " . DB_PREFIX . "modification SET xml = ? WHERE modification_id = ?"); $st->bind_param('si', $dst['xml'], $id); $ok = $st->execute();
foreach ($todo as $t) {
    $st = $db->prepare("UPDATE " . DB_PREFIX . "category_description SET meta_description = ? WHERE category_id = ? AND language_id = ? AND meta_description = ?");
    $st->bind_param('siis', $t[3], $t[0], $t[1], $t[2]); $ok = $st->execute() && $st->affected_rows === 1 && $ok;
}
if (!$ok || $db->query("SELECT xml FROM " . DB_PREFIX . "modification WHERE modification_id = $id")->fetch_row()[0] !== $dst['xml']) { $db->rollback(); fwrite(STDERR, "rolled back\n"); exit(1); }
$db->commit(); file_put_contents($file, $dst['header']);
echo "applied, backup $b\n";
