<?php
/**
 * Writes new descriptions into cards whose description is empty (left empty by clean.php).
 * Input: a JSON list [[product_id, language_id, html], ...]. A row is written only while the live description
 * has no text and no image; anything else stops the run before the first write.
 *
 *   apply <ls|prod> <texts.json> <backup dir>
 *   check <ls|prod> <texts.json>      read only: every row equals its text
 */
ini_set('memory_limit', '1024M');
list(, $cmd, $site, $file, $dir) = array_pad($argv, 5, '');
if (!in_array($cmd, array('apply', 'check'), true) || !in_array($site, array('ls', 'prod'), true) || !is_file($file) || ($cmd === 'apply' && !is_dir($dir))) {
    fwrite(STDERR, "usage: fill.php <apply|check> <ls|prod> <texts.json> [backup dir]\n"); exit(2);
}
function stop($msg) { fwrite(STDERR, "STOP: $msg\n"); exit(1); }
function is_empty_desc($s) {
    $h = html_entity_decode(html_entity_decode($s, ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8');
    if (stripos($h, '<img') !== false) return false;
    return trim(str_replace("\xC2\xA0", ' ', strip_tags($h))) === '';
}
$rows = json_decode(file_get_contents($file), true);
if (!$rows) stop('no rows');
require '/var/www/' . ($site === 'ls' ? 'ls.' : '') . 'radio-shop.com.ua/html/config.php';
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8mb4');
$table = DB_PREFIX . 'product_description';
$get = $db->prepare("SELECT description FROM $table WHERE product_id = ? AND language_id = ?");
$old = array(); $bad = array(); $seen = array();
foreach ($rows as $k => $r) {
    if (!is_int($r[0]) || !in_array($r[1], array(2, 3), true) || !is_string($r[2]) || trim($r[2]) === '') stop("bad row $k");
    if (isset($seen["$r[0]/$r[1]"])) stop("duplicate row $r[0]/$r[1]");
    $seen["$r[0]/$r[1]"] = 1;
    $get->bind_param('ii', $r[0], $r[1]); $get->execute(); $cur = $get->get_result()->fetch_assoc();
    if (!$cur) { $bad[] = "$r[0]/$r[1] missing"; continue; }
    if ($cmd === 'check') { if ($cur['description'] !== $r[2]) $bad[] = "$r[0]/$r[1]"; continue; }
    if (!is_empty_desc($cur['description'])) { $bad[] = "$r[0]/$r[1]"; continue; }
    $old[$k] = $cur['description'];
}
if ($bad) stop("$site: " . count($bad) . ' rows are not as expected: ' . implode(' ', array_slice($bad, 0, 20)));
if ($cmd === 'check') { echo "$site: ", count($rows), " rows equal the new texts\n"; exit(0); }
$backup = "$dir/fill_backup_{$site}_" . date('Ymd_His') . '.json';
$b = array(); foreach ($rows as $k => $r) $b[] = array($r[0], $r[1], $old[$k], $r[2]);
$json = json_encode($b, JSON_UNESCAPED_UNICODE);
if ($json === false || file_put_contents($backup, $json) !== strlen($json)) stop('backup failed');
$upd = $db->prepare("UPDATE $table SET description = ? WHERE product_id = ? AND language_id = ? AND BINARY description = BINARY ?");
$db->begin_transaction();
foreach ($rows as $k => $r) {
    $upd->bind_param('siis', $r[2], $r[0], $r[1], $old[$k]); $upd->execute();
    if ($upd->affected_rows !== 1) { $db->rollback(); stop("rolled back, row changed meanwhile: $r[0]/$r[1]"); }
}
$db->commit();
echo "$site: written ", count($rows), " rows, backup $backup\n";
