<?php
/**
 * Wrong words in FNIRSI card names, by Vadym's word. Rules file = {pid: [[from, to], ...]}, applied in order to name, meta_title,
 * description of both languages (a RU string matches only the RU row, a UK string only the UK one). URLs are not touched. lsphp74.
 *   name_fix_r1.json    - 2026-12-22 "исправляй": 7799144 DSP150 -> DPS-150, 7804204 HS02A-K -> HS02A-C2
 *   name_fix_erd10.json - 2026-12-22 "да, переименовать": 7806786 "Дозиметр-радиометр" -> "Электромагнитный детектор" (EMF meter)
 *   name_fix.php <config.php> <journal dir> <rules.json> [apply]   - without apply: prints what changes
 * After the write, no "from" may be left in any field, else everything rolls back.
 */
require $argv[1]; $dir = $argv[2]; $R = json_decode(file_get_contents($argv[3]), true); $go = isset($argv[4]) && $argv[4] === 'apply';
if (!$R) exit("bad rules file\n");
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$J = array(); $n = 0;
if ($go) $m->begin_transaction();
foreach ($R as $pid => $rules) {
    $pid = (int)$pid;
    foreach ($m->query("SELECT language_id, name, meta_title, description FROM oc_product_description WHERE product_id=$pid") as $x) {
        $J[$pid][$x['language_id']] = $x;
        foreach (array('name', 'meta_title', 'description') as $f) {
            $v = $x[$f];
            foreach ($rules as $r) $v = str_replace($r[0], $r[1], $v);
            if ($v === $x[$f]) continue;
            $n++;
            echo "$pid L{$x['language_id']} $f: ", mb_substr(strip_tags(html_entity_decode($v)), 0, 90), "\n";
            if ($go) { $st = $m->prepare("UPDATE oc_product_description SET $f=? WHERE product_id=? AND language_id=?"); $st->bind_param('sii', $v, $pid, $x['language_id']); $st->execute(); }
        }
    }
}
if ($go) {
    $jf = "$dir/name_fix_{$m->query('SELECT DATABASE()')->fetch_row()[0]}_" . date('Ymd_His') . '.json';
    if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) { $m->rollback(); exit("journal not written\n"); }
    foreach ($R as $pid => $rules)
        foreach ($m->query('SELECT name, meta_title, description FROM oc_product_description WHERE product_id=' . (int)$pid) as $x)
            foreach ($rules as $r) if (strpos(implode(' ', $x), $r[0]) !== false) { $m->rollback(); exit("$pid: \"{$r[0]}\" still there, rolled back\n"); }
    $m->commit(); echo "$n fields written, journal $jf\n";
} else echo "$n fields to change (dry run)\n";
