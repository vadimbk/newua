<?php
// Write plan.tsv (product_id, field, value, source) into oc_product.mpn / oc_product.isbn.
// Guard: every product must still have the upc and the empty target field it had in the export;
// any difference stops the run before writing. One transaction, journal of old values.
// Usage: lsphp74 scripts/gtin_mpn/apply.php --db=ls|prod --dir=<dir with plan.tsv and export.jsonl> [--apply]
$opt = getopt('', ['db:', 'dir:', 'apply']);
$db = $opt['db'] ?? '';
$dir = rtrim($opt['dir'] ?? '', '/');
if (!in_array($db, ['ls', 'prod'], true) || !is_file("$dir/plan.tsv") || !is_file("$dir/export.jsonl")) {
    fwrite(STDERR, "usage: apply.php --db=ls|prod --dir=<dir> [--apply]\n");
    exit(1);
}
$cfg = $db === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php';
$s = file_get_contents($cfg);
preg_match_all("/define\('(DB_\w+)',\s*'([^']*)'/", $s, $mm);
$d = array_combine($mm[1], $mm[2]);
$m = new mysqli($d['DB_HOSTNAME'], $d['DB_USERNAME'], $d['DB_PASSWORD'], $d['DB_DATABASE'], (int)($d['DB_PORT'] ?? 3306));
$m->set_charset('utf8mb4');
$t = $d['DB_PREFIX'] . 'product';

$export = [];
foreach (file("$dir/export.jsonl") as $line) {
    $r = json_decode($line, true);
    $export[$r['product_id']] = $r;
}
$plan = [];
foreach (file("$dir/plan.tsv", FILE_IGNORE_NEW_LINES) as $line) {
    [$pid, $field, $value] = explode("\t", $line);
    if (!in_array($field, ['mpn', 'isbn'], true) || !isset($export[$pid])) {
        exit("bad plan line: $line\n");
    }
    $plan[] = [(int)$pid, $field, $value];
}

$ids = array_unique(array_map(function ($p) { return $p[0]; }, $plan));
$now = [];
foreach (array_chunk($ids, 2000) as $chunk) {
    $q = $m->query("SELECT product_id, upc, mpn, isbn FROM `$t` WHERE product_id IN (" . implode(',', $chunk) . ")");
    while ($r = $q->fetch_assoc()) {
        $now[$r['product_id']] = $r;
    }
}
$diff = [];
foreach ($plan as [$pid, $field, $value]) {
    $e = $export[$pid];
    $n = $now[$pid] ?? null;
    if (!$n) { $diff[] = "$pid gone"; continue; }
    if ($n['upc'] !== $e['upc']) $diff[] = "$pid upc changed: {$e['upc']} -> {$n['upc']}";
    if ($n[$field] !== $e[$field] || trim($n[$field]) !== '') $diff[] = "$pid $field is now '{$n[$field]}'";
}
if ($diff) {
    echo count($diff), " differences since the export, nothing written:\n", implode("\n", array_slice($diff, 0, 30)), "\n";
    exit(2);
}
$count = array_count_values(array_map(function ($p) { return $p[1]; }, $plan));
echo "db=$db plan rows=" . count($plan) . " products=" . count($ids) . " " . json_encode($count) . "\n";
if (!isset($opt['apply'])) {
    echo "dry run, add --apply to write\n";
    exit(0);
}

$journal = "$dir/journal_{$db}_" . date('Ymd_His') . '.jsonl';
$jh = fopen($journal, 'w');
$m->begin_transaction();
$st = ['mpn' => $m->prepare("UPDATE `$t` SET mpn = ? WHERE product_id = ? AND mpn = ''"),
       'isbn' => $m->prepare("UPDATE `$t` SET isbn = ? WHERE product_id = ? AND isbn = ''")];
$done = 0;
foreach ($plan as [$pid, $field, $value]) {
    $st[$field]->bind_param('si', $value, $pid);
    $st[$field]->execute();
    if ($st[$field]->affected_rows !== 1) {
        $m->rollback();
        exit("product $pid $field: affected " . $st[$field]->affected_rows . ", rolled back\n");
    }
    fwrite($jh, json_encode(['product_id' => $pid, 'field' => $field, 'old' => '', 'new' => $value], JSON_UNESCAPED_UNICODE) . "\n");
    $done++;
}
// read back before commit
$bad = 0;
foreach (array_chunk($plan, 2000) as $chunk) {
    $want = [];
    foreach ($chunk as [$pid, $field, $value]) $want[$pid][$field] = $value;
    $q = $m->query("SELECT product_id, mpn, isbn FROM `$t` WHERE product_id IN (" . implode(',', array_keys($want)) . ")");
    while ($r = $q->fetch_assoc()) {
        foreach ($want[$r['product_id']] as $f => $v) if ($r[$f] !== $v) $bad++;
    }
}
if ($bad) {
    $m->rollback();
    exit("$bad values differ on read-back, rolled back\n");
}
$m->commit();
fclose($jh);
echo "written $done, journal $journal\n";
