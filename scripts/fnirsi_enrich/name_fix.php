<?php
/**
 * Wrong model in two FNIRSI card names (Vadym 2026-12-22 "исправляй"): 7799144 DSP150 -> DPS-150, 7804204 HS02A-K -> HS02A-C2
 * (the card text, photo and RU URL are the C2 tip). Fields: name, meta_title, description, both languages. URLs are not touched. lsphp74.
 *   name_fix.php <config.php> <journal dir> [apply]   - without apply: prints what changes
 */
$R = array(7799144 => array('DSP150', 'DPS-150'), 7804204 => array('HS02A-K', 'HS02A-C2'));
require $argv[1]; $dir = $argv[2]; $go = isset($argv[3]) && $argv[3] === 'apply';
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$J = array(); $n = 0;
if ($go) $m->begin_transaction();
foreach ($R as $pid => $r) {
    foreach ($m->query("SELECT language_id, name, meta_title, description FROM oc_product_description WHERE product_id=$pid") as $x) {
        $J[$pid][$x['language_id']] = $x;
        foreach (array('name', 'meta_title', 'description') as $f) {
            if (strpos($x[$f], $r[0]) === false) continue;
            $v = str_replace($r[0], $r[1], $x[$f]); $n++;
            echo "$pid L{$x['language_id']} $f: ", mb_substr(strip_tags(html_entity_decode($v)), 0, 70), "\n";
            if ($go) { $st = $m->prepare("UPDATE oc_product_description SET $f=? WHERE product_id=? AND language_id=?"); $st->bind_param('sii', $v, $pid, $x['language_id']); $st->execute(); }
        }
    }
}
if ($go) {
    $jf = "$dir/name_fix_{$m->query('SELECT DATABASE()')->fetch_row()[0]}_" . date('Ymd_His') . '.json';
    if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) { $m->rollback(); exit("journal not written\n"); }
    foreach ($R as $pid => $r) foreach ($m->query("SELECT name, meta_title, description FROM oc_product_description WHERE product_id=$pid") as $x)
        if (strpos(implode(' ', $x), $r[0]) !== false) { $m->rollback(); exit("$pid: old model still there, rolled back\n"); }
    $m->commit(); echo "$n fields written, journal $jf\n";
} else echo "$n fields to change (dry run)\n";
