<?php
/**
 * Writes the reviewed word plan data/desc_words/plan_<ls|prod>.json ([product_id, field, old, new, language_id], made by desc_plan.py or
 * names_plan.py; language_id may be missing = 3) into product_description. A field is written only while it still equals "old". Idempotent.
 * Also writes data/desc_words/live_<site>.json for purge_check.sh / live.py.
 *
 * Usage: lsphp74 desc_apply.php <ls|prod> [--apply]
 */
$site = $argv[1] ?? ''; $apply = in_array('--apply', $argv, true);
if (!in_array($site, array('ls', 'prod'), true)) { fwrite(STDERR, "usage: desc_apply.php <ls|prod> [--apply]\n"); exit(2); }
require '/var/www/' . ($site === 'ls' ? 'ls.' : '') . 'radio-shop.com.ua/html/config.php';
$plan = json_decode(file_get_contents(__DIR__ . "/data/desc_words/plan_$site.json"), true);
if (!$plan) { fwrite(STDERR, "no plan\n"); exit(1); }
$fields = array('name', 'meta_title', 'meta_description', 'description', 'tag');
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8mb4');
$table = DB_PREFIX . 'product_description';
$get = $db->prepare("SELECT name, meta_title, meta_description, description, tag FROM $table WHERE product_id = ? AND language_id = ?");
$upd = array(); $done = 0; $other = array(); $live = array();
foreach ($plan as $u) {
    $u[4] = isset($u[4]) ? (int)$u[4] : 3;
    if (!in_array($u[4], array(2, 3), true)) { fwrite(STDERR, "bad language\n"); exit(1); }
    if (!in_array($u[1], $fields, true)) { fwrite(STDERR, "bad field {$u[1]}\n"); exit(1); }
    if ($u[1] !== 'description' && $u[1] !== 'tag' && mb_strlen($u[3], 'UTF-8') > 255) { fwrite(STDERR, "{$u[0]} {$u[1]} longer than 255\n"); exit(1); }
    $get->bind_param('ii', $u[0], $u[4]); $get->execute(); $row = $get->get_result()->fetch_assoc();
    $now = $row ? (string)$row[$u[1]] : null;
    if ($now === $u[3]) { $done++; }
    elseif ($now === $u[2]) { $upd[] = $u; }
    else { $other[] = $u[0] . '/' . $u[4] . '/' . $u[1]; continue; }
    if ($u[1] !== 'tag') $live[$u[0] . '/' . $u[4]][$u[1]] = array('new' => $u[1] === 'description' ? html_entity_decode($u[3], ENT_QUOTES, 'UTF-8') : $u[3]);
}
file_put_contents(__DIR__ . "/data/desc_words/live_$site.json", json_encode($live, JSON_UNESCAPED_UNICODE));
echo "$site: to write ", count($upd), ', already done ', $done, ', changed by somebody else ', count($other), ' ', implode(' ', array_slice($other, 0, 10)), "\n";
if (!$apply || !$upd) { exit($other ? 1 : 0); }
$f = '/var/www/radio-shop.com.ua/save/desc_words_' . $site . '_' . date('Ymd_His') . '_' . getmypid() . '.json';
$json = json_encode($upd, JSON_UNESCAPED_UNICODE);
if (!$json || file_put_contents($f, $json) !== strlen($json)) { fwrite(STDERR, "backup failed\n"); exit(1); }
$db->begin_transaction();
foreach ($fields as $name) { $st[$name] = $db->prepare("UPDATE $table SET $name = ? WHERE product_id = ? AND language_id = ? AND BINARY $name = BINARY ?"); }
foreach ($upd as $u) {
    $s = $st[$u[1]]; $s->bind_param('siis', $u[3], $u[0], $u[4], $u[2]);
    if (!$s->execute() || $s->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "not updated, rolled back: {$u[0]}/{$u[1]} {$db->error}\n"); exit(1); }
}
$db->commit();
echo "applied, backup $f\n";
