<?php
// Google feed templates (oc_ocext_feed_generator_google_setting): gtin from the isbn column, mpn from the mpn column.
// Usage: lsphp74 scripts/gtin_mpn/feed_settings.php --db=ls|prod --ids=2,3 [--apply]  (backup JSON printed to save dir)
$opt = getopt('', ['db:', 'ids:', 'apply']);
$db = $opt['db'] ?? '';
$ids = array_filter(array_map('intval', explode(',', $opt['ids'] ?? '')));
if (!in_array($db, ['ls', 'prod'], true) || !$ids) exit("usage: --db=ls|prod --ids=2,3 [--apply]\n");
$root = $db === 'prod' ? '/var/www/radio-shop.com.ua' : '/var/www/ls.radio-shop.com.ua';
$s = file_get_contents("$root/html/config.php");
preg_match_all("/define\('(DB_\w+)',\s*'([^']*)'/", $s, $mm);
$d = array_combine($mm[1], $mm[2]);
$m = new mysqli($d['DB_HOSTNAME'], $d['DB_USERNAME'], $d['DB_PASSWORD'], $d['DB_DATABASE'], (int)($d['DB_PORT'] ?? 3306));
$m->set_charset('utf8mb4');
$t = $d['DB_PREFIX'] . 'ocext_feed_generator_google_setting';
$backup = [];
foreach ($ids as $id) {
    $r = $m->query("SELECT setting FROM `$t` WHERE setting_id = $id AND setting_type = 'template_setting'")->fetch_assoc();
    if (!$r) exit("setting $id not found\n");
    $backup[$id] = $r['setting'];
    $j = json_decode($r['setting'], true);
    if (!is_array($j)) exit("setting $id is not JSON\n");
    $before = json_encode(['gtin' => $j['gtin'] ?? null, 'mpn' => $j['mpn'] ?? null]);
    $j['gtin']['field']['status'] = 'isbn';
    $j['mpn']['field']['status'] = 'mpn';
    foreach (['gtin', 'mpn'] as $f) {
        $j[$f]['field'] += ['composite_db_column' => '', 'text_field' => ''];
    }
    echo "setting $id: $before -> " . json_encode(['gtin' => $j['gtin'], 'mpn' => $j['mpn']]) . "\n";
    if (isset($opt['apply'])) {
        $v = $m->real_escape_string(json_encode($j, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
        $m->query("UPDATE `$t` SET setting = '$v' WHERE setting_id = $id AND setting_type = 'template_setting'");
        $chk = json_decode($m->query("SELECT setting FROM `$t` WHERE setting_id = $id")->fetch_assoc()['setting'], true);
        echo "  written: gtin=" . $chk['gtin']['field']['status'] . " mpn=" . $chk['mpn']['field']['status'] . "\n";
    }
}
$dir = "/var/www/ls.radio-shop.com.ua/save/gtin_mpn_20261222";
file_put_contents("$dir/feed_settings_{$db}_" . date('Ymd_His') . ".json", json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
