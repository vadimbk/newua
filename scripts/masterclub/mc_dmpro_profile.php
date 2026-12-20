<?php
/**
 * Install / remove the DMPRO profile that writes Masterclub price-floor prices (feed of mc_price_floor.php).
 *
 * The profile is a copy of the working "Masterclub-parsing-13022026" profile (upc = 'MC' . sku, only_update_data)
 * where the stock column is dropped and the price column is mapped like in "Hoegert-parsing-13022026"
 * (product___price_advanced), but without any rate: the feed already holds the site price in USD.
 * The feed is read from a local file (file://), so purchase prices never go through the web server.
 *
 * All profiles live in one JSON row (oc_ocext_csv_ocext_dmpro_setting.key = 'odmpro_tamplate_data'),
 * the cron links (tokens) in another ('odmpro_update_csv_link'). Both rows are saved to --backup-dir first.
 *
 * Usage (lsphp74):
 *   php scripts/masterclub/mc_dmpro_profile.php install --config=html/config.php --name=Masterclub-price-floor-19122026
 *       --token=mc-floor-19122026 --feed=/abs/path/mc_price_floor_ls.csv --backup-dir=save/masterclub [--limit=1000] [--dry-run]
 *   php scripts/masterclub/mc_dmpro_profile.php uninstall --config=... --name=... --backup-dir=... [--dry-run]
 */
require __DIR__ . '/../lib/import_common.php';

const SRC_PROFILE = 'Masterclub-parsing-13022026';
const PRICE_PROFILE = 'Hoegert-parsing-13022026';

$o = opts();
$cmd = $o['_cmd'];
if ($cmd !== 'install' && $cmd !== 'uninstall') fail('usage: install|uninstall --config=... --name=... --backup-dir=...');
$name = need($o, 'name');
$dry = isset($o['dry-run']);
$m = db_connect(need($o, 'config'));

q($m, 'START TRANSACTION');
$raw = array();
foreach (rows($m, "SELECT setting_id, `key`, value FROM oc_ocext_csv_ocext_dmpro_setting
                   WHERE `key` IN ('odmpro_tamplate_data','odmpro_update_csv_link') FOR UPDATE") as $r)
    $raw[$r['key']] = $r;
if (count($raw) !== 2) fail('DMPRO setting rows not found');
foreach ($raw as $k => $r)
    if (json_encode(json_decode($r['value'], true)) !== $r['value']) fail("$k does not round-trip through json_encode");
$profiles = json_decode($raw['odmpro_tamplate_data']['value'], true);
$links = json_decode($raw['odmpro_update_csv_link']['value'], true);

$by_name = array();
foreach ($profiles as $h => $p) $by_name[isset($p['name']) ? $p['name'] : ''][] = $h;

$backup = rtrim(need($o, 'backup-dir'), '/') . '/dmpro_settings_' . $m->db_name . '_' . date('Ymd_His') . "_$cmd.json";
$save_backup = function () use ($raw, $backup) {
    if (file_put_contents($backup, json_encode($raw, JSON_UNESCAPED_UNICODE)) === false) fail("cannot write $backup");
    say("backup: $backup");
};

if ($cmd === 'install') {
    $token = need($o, 'token');
    $feed = need($o, 'feed');
    if ($feed[0] !== '/') fail('--feed must be an absolute path');
    if (isset($by_name[$name])) fail("profile '$name' already exists");
    foreach ($links as $l) if ($l['token'] === $token) fail("token '$token' already exists");
    foreach (array(SRC_PROFILE, PRICE_PROFILE) as $n)
        if (!isset($by_name[$n]) || count($by_name[$n]) !== 1) fail("source profile '$n' not found or not unique");
    $src_hash = $by_name[SRC_PROFILE][0];
    $src = $profiles[$src_hash];
    $price_src = $profiles[$by_name[PRICE_PROFILE][0]];
    if (trim($src['group_id_box']['left_prefix']) !== 'MC') fail('source profile prefix is not MC');
    if (!isset($price_src['type_data_column']['price']['db_table___db_column'])
        || $price_src['type_data_column']['price']['db_table___db_column'] !== 'product___price_advanced') fail('price block not found');
    if ($src['type_change'] !== 'only_update_data') fail('source profile is not only_update_data');
    if ($src['currency_code'] !== 'UAH' || $src['currency_code_to'] !== 'UAH') fail('unexpected source currencies');

    $hash = md5($name);
    if (isset($profiles[$hash])) fail("hash $hash already used");
    $p = $src;
    $p['id'] = $hash;
    $p['name'] = $name;
    $p['file_url'] = 'file://' . $feed;
    $p['file_upload'] = '';
    $p['new_file_upload'] = '';
    $p['start'] = '1';
    // rows per step; DMPRO chains the next step through a request to the site itself, which fails on staging
    // (port 443 does not reach the vhost from the box), so one step must cover the whole feed
    $p['limit'] = isset($o['limit']) ? (string)(int)$o['limit'] : '1000';
    $p['export_field_name'] = array('0' => array('sku' => 'sku', 'price' => 'price'), $hash => array('sku' => 'sku', 'price' => 'price'));
    $p['excel_column_name_by_column_name'] = array(
        'sku' => $src['excel_column_name_by_column_name']['sku'],
        'price' => $src['excel_column_name_by_column_name']['price'],
    );
    $p['type_data'] = array('sku' => 'product', 'price' => 'product');
    // The stock profiles set disable_quantity=0: before the import DMPRO zeroes the quantity of EVERY card of the
    // group (upc LIKE 'MC%'), then the file sets the stock again. A price-only profile must never do that
    // (2026-12-19 on ls it zeroed 961 cards). Group updates: none.
    $p['group_id_box']['disable_quantity'] = '';
    $p['group_id_box']['disable_price'] = '';
    $p['group_id_box']['disable_product'] = '0';
    $price = $price_src['type_data_column']['price'];
    $price['additinal_settings']['price_rate'] = '';     // feed holds USD already
    $price['additinal_settings']['price_delta'] = '';
    $price['additinal_settings']['price_around'] = '1';  // keep 4 decimals, no rounding to integer
    foreach ($price['additinal_settings']['price_range'] as $i => $r)
        $price['additinal_settings']['price_range'][$i] = array('from' => '', 'to' => '', 'multiply' => '', 'plus' => '');
    $p['type_data_column'] = array('sku' => $src['type_data_column']['sku'], 'price' => $price);
    if ($p['type_data_column']['sku']['additinal_settings']['identificator_type'] !== 'upc') fail('sku is not matched by upc');
    $profiles[$hash] = $p;

    // link template: the source profile's link, else any link (dev has no links for most profiles)
    $src_link = null;
    $max_id = 0;
    foreach ($links as $id => $l) {
        $max_id = max($max_id, (int)$id);
        if ($l['tamplate_data_id'] === $src_hash || !$src_link) $src_link = $l;
    }
    if (!$src_link) fail('no link to copy');
    $src_link['status'] = '1';
    $link = $src_link;
    $link['id'] = (string)($max_id + 1);
    $link['tamplate_data_id'] = $hash;
    $link['token'] = $token;
    $links[$link['id']] = $link;
    say("profile $hash '$name' <- " . SRC_PROFILE . " + price block of " . PRICE_PROFILE . ", file " . $p['file_url']);
    say("link {$link['id']} token $token");
} else {
    if (!isset($by_name[$name]) || count($by_name[$name]) !== 1) fail("profile '$name' not found or not unique");
    $hash = $by_name[$name][0];
    unset($profiles[$hash]);
    foreach ($links as $id => $l) if ($l['tamplate_data_id'] === $hash) { unset($links[$id]); say("link $id token {$l['token']} removed"); }
    say("profile $hash '$name' removed");
}

if ($dry) {
    q($m, 'ROLLBACK');
    say('dry run, nothing written');
    exit(0);
}
$save_backup();
$st = $m->prepare('UPDATE oc_ocext_csv_ocext_dmpro_setting SET value=? WHERE setting_id=?');
foreach (array('odmpro_tamplate_data' => $profiles, 'odmpro_update_csv_link' => $links) as $k => $v) {
    $json = json_encode($v);
    if ($json === false || json_decode($json, true) === null) fail("cannot encode $k");
    $id = (int)$raw[$k]['setting_id'];
    $st->bind_param('si', $json, $id);
    if (!$st->execute()) fail("update $k: " . $st->error);
}
q($m, 'COMMIT');
// read back
foreach (rows($m, "SELECT `key`, value FROM oc_ocext_csv_ocext_dmpro_setting WHERE `key` IN ('odmpro_tamplate_data','odmpro_update_csv_link')") as $r) {
    $want = json_encode($r['key'] === 'odmpro_tamplate_data' ? $profiles : $links);
    if ($r['value'] !== $want) fail("read-back mismatch in {$r['key']}");
}
say('written and verified');
