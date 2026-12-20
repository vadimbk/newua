<?php
/**
 * Writes the reviewed tag plan data/tags/plan.json ([product_id, language_id, old, new], made by tags_plan.py).
 * A row is written only while the stored tag still equals "old"; rows that already hold "new" are skipped. Idempotent.
 *
 * Usage: lsphp74 tags_apply.php --root=/var/www/ls.radio-shop.com.ua [--apply]
 */
$o = getopt('', array('root:', 'apply'));
if (empty($o['root'])) { fwrite(STDERR, "usage: --root=<site root> [--apply]\n"); exit(2); }
require rtrim($o['root'], '/') . '/html/config.php';
$plan = json_decode(file_get_contents(__DIR__ . '/data/tags/plan.json'), true);
if (!$plan) { fwrite(STDERR, "no plan\n"); exit(1); }
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8mb4');
$now = array();
foreach ($db->query("SELECT product_id, language_id, tag FROM " . DB_PREFIX . "product_description WHERE language_id IN (2, 3)") as $r) { $now[$r['product_id'] . '/' . $r['language_id']] = (string)$r['tag']; }
$upd = array(); $done = 0; $other = array();
foreach ($plan as $u) {
    $k = $u[0] . '/' . $u[1];
    if (!isset($now[$k])) { $other[] = $k; }
    elseif ($now[$k] === $u[3]) { $done++; }
    elseif ($now[$k] === $u[2]) { $upd[] = $u; }
    else { $other[] = $k; }
}
echo DB_DATABASE, ': to write ', count($upd), ', already done ', $done, ', changed by somebody else ', count($other), ' ', implode(' ', array_slice($other, 0, 10)), "\n";
if (!isset($o['apply']) || !$upd) { exit($other ? 1 : 0); }
$f = '/var/www/radio-shop.com.ua/save/tags_lang_' . DB_DATABASE . '_' . date('Ymd_His') . '_' . getmypid() . '.json';
$json = json_encode($upd, JSON_UNESCAPED_UNICODE);
if (!$json || file_put_contents($f, $json) !== strlen($json)) { fwrite(STDERR, "backup failed\n"); exit(1); }
$db->begin_transaction();
$st = $db->prepare("UPDATE " . DB_PREFIX . "product_description SET tag = ? WHERE product_id = ? AND language_id = ? AND COALESCE(tag, '') = ?");
foreach ($upd as $u) {
    $st->bind_param('siis', $u[3], $u[0], $u[1], $u[2]);
    if (!$st->execute() || $st->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "not updated, rolled back: {$u[0]}/{$u[1]} {$db->error}\n"); exit(1); }
}
$db->commit();
echo "applied, backup $f\n";
