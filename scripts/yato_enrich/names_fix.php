<?php
/** names_fix.php plan|apply|rollback <config.php> <names_fix.json> [journal.json]: product names by pid and language; inside meta_title, meta_description, custom_alt, tag and keyword only the old name itself is replaced.
 *  URLs, prices, categories untouched. One transaction, journal names_before_<db>_<time>.json next to the json. lsphp74 */
$cmd = $argv[1]; require $argv[2]; require __DIR__ . '/../lib/import_common.php'; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8mb4'); $F = array('meta_title', 'meta_description', 'meta_keyword', 'custom_alt'); $dec = function ($s) { return html_entity_decode(html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8'); };
/** the head of a meta text still holds a number (or word) that the new name dropped */
function stale($p, $h) { preg_match_all('/\d+(?:[.,]\d+)?/', $p[0], $a); preg_match_all('/\d+(?:[.,]\d+)?/', $p[1], $b); foreach (array_diff($a[0], $b[0]) as $x) if (preg_match('/(?<![\d.,-])' . preg_quote($x, '/') . '(?!\d)/', $h)) return true;
    return (bool)preg_match('/LED|діодн|диодн|ковпач|колпач|POWERUP|безщітк|бесщет|Мультиметр/iu', $h) && !preg_match('/LED/', $p[1]); }
$put = function ($pid, $l, $row) use ($m) { $s = array(); foreach ($row as $k => $v) $s[] = "`$k`='" . $m->real_escape_string($v) . "'"; $m->query('UPDATE oc_product_description SET ' . implode(',', $s) . " WHERE product_id=$pid AND language_id=$l"); };
if ($cmd === 'rollback') { $J = json_decode(file_get_contents($argv[4]), true); $m->begin_transaction(); foreach ($J as $pid => $x) foreach ($x as $l => $r) $put((int)$pid, (int)$l, $r); $m->commit(); echo count($J), " cards rolled back\n"; exit; }
$J = json_decode(file_get_contents($argv[3]), true); $B = array(); $n = array('names' => 0, 'meta_title' => 0, 'meta_description' => 0, 'meta_keyword' => 0, 'custom_alt' => 0, 'already' => 0, 'meta without the name' => 0); $W = array(); $miss = array();
foreach ($J as $pid => $x) foreach ($x as $l => $p) {
    $r = $m->query('SELECT name,' . implode(',', $F) . ' FROM oc_product_description WHERE product_id=' . (int)$pid . ' AND language_id=' . (int)$l)->fetch_assoc(); $norm = function ($s) use ($dec) { return trim(preg_replace('/\s+/u', ' ', $dec($s))); };
    if ($norm($r['name']) === $p[1]) { $n['already']++; continue; } if ($norm($r['name']) !== $norm($p[0])) { echo "changed: $pid $l $r[name]\n"; exit(1); }
    $w = array('name' => oc($p[1])); $n['names']++;
    foreach ($F as $f) { if ((string)$r[$f] === '') continue; $v = $r[$f]; $c = 0; foreach (array($r['name'], $dec($r['name']), trim($r['name'])) as $old) { $v2 = str_replace($old, $old === $r['name'] || $old === trim($r['name']) ? $w['name'] : $p[1], $v, $c); if ($c) { $v = $v2; break; } }
        if ($c) { $w[$f] = mb_substr($v, 0, 255); $n[$f]++; } elseif (preg_match('/^(.*?)( (?:по выгодной|купить |за вигідн|по вигідн|- купити|- Купити|купити ).*)$/us', $v, $q) && stale($p, $q[1])) { $w[$f] = mb_substr($w['name'] . $q[2], 0, 255); $n[$f]++; $n['meta by its head'] = (isset($n['meta by its head']) ? $n['meta by its head'] : 0) + 1; }
        elseif ($f !== 'meta_keyword') { $n['meta without the name']++; $miss[] = "$pid\t$l\t$f\t" . mb_substr($r[$f], 0, 140); } }
    $W[$pid][$l] = $w; $B[$pid][$l] = array_intersect_key($r, $w);
}
echo DB_DATABASE, ' ', json_encode($n), "\n"; file_put_contents(dirname($argv[3]) . '/names_meta_miss.tsv', implode("\n", $miss));
if ($cmd !== 'apply') exit;
$jf = dirname($argv[3]) . '/names_before_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($B, JSON_UNESCAPED_UNICODE))) exit("journal not written\n");
$m->begin_transaction(); foreach ($W as $pid => $x) foreach ($x as $l => $w) $put((int)$pid, (int)$l, $w); $m->commit(); echo 'written, journal ', $jf, "\n";
