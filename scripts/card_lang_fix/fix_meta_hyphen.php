<?php
/**
 * "интернет-магазин" / "інтернет-магазин" with a hyphen in the stored texts: meta_title, meta_description and
 * description of categories and OCFilter landing pages (RU and UK), and the shop rating request letter (oc_setting +
 * language files). The page description matters too: it becomes the meta description when that one is empty.
 * Product descriptions and the public offer (information 22) are covered too. Product metas are not touched: the storefront does not show them.
 * The formulas are handled by fix_seo_formulas.php.
 * The script is idempotent.
 *
 * Usage: lsphp74 fix_meta_hyphen.php --root=/var/www/ls.radio-shop.com.ua [--show] [--apply]
 */
$o = getopt('', array('root:', 'show', 'apply'));
if (empty($o['root'])) { fwrite(STDERR, "usage: --root=<site root> [--show] [--apply]\n"); exit(2); }
$root = rtrim($o['root'], '/');
require $root . '/html/config.php';

function fix($s)
{
    // two titles also have the genitive after "в" instead of the locative
    $s = preg_replace(array('/(?<!\p{L})в интернет магазина(?!\p{L})/u', '/(?<!\p{L})в інтернет магазина(?!\p{L})/u'), array('в интернет-магазине', 'в інтернет-магазині'), $s);
    return preg_replace('/([ИиІі]нтернет)(?: |\x{A0}|&nbsp;|&amp;nbsp;)+(?=магазин)/u', '$1-', $s);
}

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');
$todo = array(); // table, where, field, old, new
foreach (array('category_description' => 'category_id', 'ocfilter_page_description' => 'ocfilter_page_id') as $table => $key) {
    foreach ($db->query("SELECT $key AS id, language_id, meta_title, meta_description, description FROM " . DB_PREFIX . $table)->fetch_all(MYSQLI_ASSOC) as $r) {
        foreach (array('meta_title', 'meta_description', 'description') as $f) {
            $new = fix($r[$f]);
            if ($new === $r[$f]) { continue; }
            if ($new === null) { fwrite(STDERR, "bad utf-8: $table {$r['id']}\n"); exit(1); }
            if ($f !== 'description' && mb_strlen($new) > 255) { fwrite(STDERR, "too long: $table {$r['id']}\n"); exit(1); }
            $todo[] = array($table, "$key = " . (int)$r['id'] . " AND language_id = " . (int)$r['language_id'], $f, $r[$f], $new);
        }
    }
}
foreach ($db->query("SELECT product_id AS id, language_id, description FROM " . DB_PREFIX . "product_description WHERE description LIKE '%нтернет%магазин%'")->fetch_all(MYSQLI_ASSOC) as $r) {
    $new = fix($r['description']);
    if ($new === null) { fwrite(STDERR, "bad utf-8: product {$r['id']}\n"); exit(1); }
    if ($new !== $r['description']) { $todo[] = array('product_description', 'product_id = ' . (int)$r['id'] . ' AND language_id = ' . (int)$r['language_id'], 'description', $r['description'], $new); }
}
foreach ($db->query("SELECT language_id, description FROM " . DB_PREFIX . "information_description WHERE information_id = 22")->fetch_all(MYSQLI_ASSOC) as $r) {
    $new = fix(preg_replace('/([ИиІі]нтернет) - (?=магазин)/u', '$1-', $r['description'])); // the RU text has "интернет - магазина"
    if ($new === null || $new === '') { fwrite(STDERR, "bad text: information 22\n"); exit(1); }
    if ($new !== $r['description']) { $todo[] = array('information_description', 'information_id = 22 AND language_id = ' . (int)$r['language_id'], 'description', $r['description'], $new); }
}
foreach ($db->query("SELECT setting_id, value FROM " . DB_PREFIX . "setting WHERE code = 'shop_rating' AND `key` = 'shop_rating_request_text' AND serialized = 0")->fetch_all(MYSQLI_ASSOC) as $r) {
    $new = fix($r['value']);
    if ($new !== $r['value']) { $todo[] = array('setting', 'setting_id = ' . (int)$r['setting_id'], 'value', $r['value'], $new); }
}
$files = array();
foreach (array('ru-ru', 'uk-ua') as $l) {
    $f = "$root/html/catalog/language/$l/information/shop_rating.php";
    $s = file_get_contents($f);
    if (fix($s) !== $s) { $files[$f] = $s; }
}
$n = array();
foreach ($todo as $t) { $k = "{$t[0]}.{$t[2]}"; $n[$k] = isset($n[$k]) ? $n[$k] + 1 : 1; }
echo DB_DATABASE, ' ', json_encode($n), ', files ', count($files), "\n";
if (isset($o['show'])) { foreach ($todo as $t) { echo "  {$t[0]} {$t[1]} {$t[2]}: ", $t[0] === 'setting' || $t[2] === 'description' ? '(long text)' : $t[4], "\n"; } }
if (!isset($o['apply']) || (!$todo && !$files)) { exit(0); }

$dir = '/var/www/radio-shop.com.ua/save/meta_hyphen_' . DB_DATABASE . '_' . date('Ymd_His') . '_' . getmypid();
if (!mkdir($dir, 0770)) { exit(1); }
$json = json_encode($todo, JSON_UNESCAPED_UNICODE);
if (!$json || file_put_contents("$dir/rows.json", $json) !== strlen($json)) { fwrite(STDERR, "backup failed\n"); exit(1); }
foreach ($files as $f => $s) {
    if (file_put_contents("$dir/" . basename(dirname(dirname($f))) . '.shop_rating.php', $s) !== strlen($s)) { fwrite(STDERR, "backup failed\n"); exit(1); }
}
$db->begin_transaction();
foreach ($todo as $t) {
    $st = $db->prepare('UPDATE ' . DB_PREFIX . "{$t[0]} SET `{$t[2]}` = ? WHERE {$t[1]} AND `{$t[2]}` = ?");
    $st->bind_param('ss', $t[4], $t[3]);
    if (!$st->execute() || $st->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "not updated, rolled back: {$t[0]} {$t[1]} {$db->error}\n"); exit(1); }
    if ($db->query("SELECT `{$t[2]}` FROM " . DB_PREFIX . "{$t[0]} WHERE {$t[1]}")->fetch_row()[0] !== $t[4]) { $db->rollback(); fwrite(STDERR, "read-back differs, rolled back: {$t[0]} {$t[1]}\n"); exit(1); }
}
$db->commit();
foreach ($files as $f => $s) { file_put_contents($f, fix($s)); }
echo "applied, backup $dir\n";
