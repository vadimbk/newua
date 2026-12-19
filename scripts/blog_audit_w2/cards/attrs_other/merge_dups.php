<?php
// merge_dups.php <config.php> <backup_dir> [--apply] [--show=N] [--pairs=<tsv source_id<TAB>target_id>] [--resolve=<tsv product_id<TAB>source_id<TAB>source|target>]
// Duplicate group-8 attributes, 2026-12-19: attributes whose RU name (attr_key) and UK name (attr_loose_key) are equal
// form a group (plus explicit typo-twin pairs from --pairs). Target = the attribute an oc_status sticker rule uses
// (never removed), else the one on most cards, else the lowest id; a group with two such attributes is skipped. Card rows move to the target; a card that already has the target keeps the target text and gets the source
// text only where the target is empty; a card with different non-empty texts in both is a conflict: its source rows stay
// (the source attribute is then kept for those cards only). Sources left without rows are deleted, and their DAE module
// rows (devos attribute ext) move to the target: view flags OR-ed, empty tooltip/short_name filled, value list merged
// by RU text, category links united. Backup of every row
// touched; one transaction.
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_common.php';
$o = array('apply' => false, 'show' => 0, 'pairs' => '', 'resolve' => '');
foreach (array_slice($argv, 3) as $a) { if ($a === '--apply') $o['apply'] = true; elseif (preg_match('/^--(show|pairs|resolve)=(.*)$/', $a, $mm)) $o[$mm[1]] = $mm[2]; }
[$cfg, $bdir] = array($argv[1], $argv[2]);
$m = db_connect($cfg, !$o['apply']);
$A = array();
foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk FROM oc_attribute a
    JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
    JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=8") as $r)
    if (trim(oc_plain($r['ru'])) !== '' && trim(oc_plain($r['uk'])) !== '') $A[(int)$r['id']] = $r;
$cards = array(); foreach (rows($m, "SELECT attribute_id, COUNT(DISTINCT product_id) c FROM oc_product_attribute GROUP BY attribute_id") as $r) $cards[(int)$r['attribute_id']] = (int)$r['c'];
$ref = array();  // sticker rules (oc_status) point at these attributes: never removed
foreach (rows($m, "SELECT attribute_id a, name_attribute_id b FROM oc_status") as $r) { if ($r['a']) $ref[(int)$r['a']] = true; if ($r['b']) $ref[(int)$r['b']] = true; }
// groups
$G = array();
foreach ($A as $id => $r) $G[attr_key($r['ru']) . '|' . attr_loose_key($r['uk'])][] = $id;
$G = array_filter($G, function ($g) { return count($g) > 1; });
if ($o['pairs'] !== '') foreach (array_slice(file($o['pairs'], FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) >= 2 && isset($A[(int)$c[0]], $A[(int)$c[1]])) $G['pair:' . $c[0]] = array((int)$c[1], (int)$c[0]); }
$RES = array();  // conflict decisions: which card value wins
if ($o['resolve'] !== '') foreach (array_slice(file($o['resolve'], FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) >= 3) $RES[(int)$c[0] . '/' . (int)$c[1]] = trim($c[2]); }
$plan = array(); $st = array('resolved' => 0, 'groups' => count($G), 'skipped_two_referenced' => 0, 'sources' => 0, 'rows_moved' => 0, 'rows_filled' => 0, 'rows_dropped_same' => 0, 'rows_unified' => 0, 'conflict_cards' => 0, 'attributes_deleted' => 0);
$conf = array();
foreach ($G as $k => $ids) {
    $r_ids = array_values(array_filter($ids, function ($i) use ($ref) { return isset($ref[$i]); }));
    if (count($r_ids) > 1) { $st['skipped_two_referenced']++; continue; }
    if ($r_ids) $t = $r_ids[0];
    elseif (strpos($k, 'pair:') === 0) $t = $ids[0];
    else { usort($ids, function ($a, $b) use ($cards) { return array($cards[$b] ?? 0, $a) <=> array($cards[$a] ?? 0, $b); }); $t = $ids[0]; }
    foreach ($ids as $s) if ($s !== $t) $plan[] = array($s, $t);
}
$ops = array(); $del = array(); $virt = array();  // rows earlier sources of the same group already put into the target
foreach ($plan as list($s, $t)) {
    $st['sources']++;
    $src = array(); foreach (rows($m, "SELECT product_id, language_id, text FROM oc_product_attribute WHERE attribute_id=$s") as $r) $src[$r['product_id']][$r['language_id']] = $r['text'];
    $tgt = array(); if ($src) foreach (rows($m, "SELECT product_id, language_id, text FROM oc_product_attribute WHERE attribute_id=$t AND product_id IN (" . implode(',', array_keys($src)) . ")") as $r) $tgt[$r['product_id']][$r['language_id']] = $r['text'];
    if (isset($virt[$t])) foreach ($virt[$t] as $vp => $VL) if (isset($src[$vp])) foreach ($VL as $vl => $vt) $tgt[$vp][$vl] = $vt;
    $left = 0;
    foreach ($src as $pid => $L) {
        if (!isset($tgt[$pid])) { $ops[] = array('move', $pid, $s, $t); $st['rows_moved'] += count($L); $virt[$t][$pid] = $L; continue; }
        $clash = false;
        foreach ($L as $lang => $txt) { $tt = isset($tgt[$pid][$lang]) ? $tgt[$pid][$lang] : null;
            if (trim(oc_plain($txt)) !== '' && $tt !== null && trim(oc_plain($tt)) !== '' && val_norm($tt) !== val_norm($txt)) $clash = true; }
        if ($clash && isset($RES["$pid/$s"])) {
            $st['resolved']++;
            if ($RES["$pid/$s"] === 'source') foreach ($L as $lang => $txt) if (trim(oc_plain($txt)) !== '') { $ops[] = array('fill', $pid, $s, $t, $lang, $txt); $virt[$t][$pid][$lang] = $txt; }
            $ops[] = array('drop', $pid, $s);
            continue;
        }
        if ($clash) { $st['conflict_cards']++; $left++; if (count($conf) < 400) $conf[] = "$pid: #$s [" . oc_plain($A[$s]['uk']) . "] " . mb_substr(oc_plain(implode(' / ', $L)), 0, 60) . "  vs #$t " . mb_substr(oc_plain(implode(' / ', $tgt[$pid])), 0, 60); continue; }
        foreach ($L as $lang => $txt) {
            $tt = isset($tgt[$pid][$lang]) ? $tgt[$pid][$lang] : null;
            if ($tt === null || trim(oc_plain($tt)) === '') { if (trim(oc_plain($txt)) !== '') { $ops[] = array('fill', $pid, $s, $t, $lang, $txt); $st['rows_filled']++; $virt[$t][$pid][$lang] = $txt; } }
            elseif (trim(oc_plain($tt)) !== trim(oc_plain($txt)) && preferred($txt, $tt) === $txt) { $ops[] = array('fill', $pid, $s, $t, $lang, $txt); $st['rows_unified']++; $virt[$t][$pid][$lang] = $txt; }
            else $st['rows_dropped_same']++;
        }
        $ops[] = array('drop', $pid, $s);
    }
    if (!$left && !isset($ref[$s])) { $del[] = $s; $st['attributes_deleted']++; }
}
echo json_encode($st), "\n";
$i = 0; foreach ($plan as list($s, $t)) { if ($i++ >= (int)$o['show']) break; echo "  #$s [", oc_plain($A[$s]['ru']), " / ", oc_plain($A[$s]['uk']), "] cards=", $cards[$s] ?? 0, " -> #$t [", oc_plain($A[$t]['ru']), " / ", oc_plain($A[$t]['uk']), "] cards=", $cards[$t] ?? 0, "\n"; }
if ($conf) { echo "conflicts:\n"; foreach ($conf as $c) echo "  $c\n"; }
if (!$o['apply']) { echo "dry-run\n"; exit(0); }
// backup
$ids = array_unique(array_merge(array_column($plan, 0), array_column($plan, 1)));
$dae = array();
foreach (array('oc_dae_attribute', 'oc_dae_attribute_description', 'oc_dae_attribute_value', 'oc_dae_attribute_value_description', 'oc_dae_category', 'oc_dae_view_attribute_in_category') as $tb)
    $dae[$tb] = rows($m, "SELECT * FROM $tb WHERE attribute_id IN (" . implode(',', $ids) . ")");
$bk = array('dae' => $dae, 'product_attribute' => rows($m, "SELECT * FROM oc_product_attribute WHERE attribute_id IN (" . implode(',', $ids) . ")"),
            'attribute' => rows($m, "SELECT * FROM oc_attribute WHERE attribute_id IN (" . implode(',', $ids) . ")"),
            'attribute_description' => rows($m, "SELECT * FROM oc_attribute_description WHERE attribute_id IN (" . implode(',', $ids) . ")"), 'plan' => $plan);
$b = rtrim($bdir, '/') . '/attr_merge_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or fail("cannot write $b");
echo "backup: $b (", count($bk['product_attribute']), " rows)\n";
q($m, 'START TRANSACTION');
try {
    foreach ($ops as $op) {
        if ($op[0] === 'move') q($m, "UPDATE oc_product_attribute SET attribute_id={$op[3]} WHERE attribute_id={$op[2]} AND product_id={$op[1]}");
        elseif ($op[0] === 'fill') q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ({$op[1]}, {$op[3]}, {$op[4]}, " . e($m, $op[5]) . ") ON DUPLICATE KEY UPDATE text=VALUES(text)");
        else q($m, "DELETE FROM oc_product_attribute WHERE attribute_id={$op[2]} AND product_id={$op[1]}");
    }
    $tgt_of = array(); foreach ($plan as list($s0, $t0)) $tgt_of[$s0] = $t0;
    foreach ($del as $s) {
        if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=$s LIMIT 1")) throw new RuntimeException("attribute $s still has rows");
        dae_move($m, $s, $tgt_of[$s]);
        q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$s"); q($m, "DELETE FROM oc_attribute WHERE attribute_id=$s");
    }
    q($m, 'COMMIT');
} catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
echo "written: ops=", count($ops), " attributes deleted=", count($del), "\n";

/** DAE module rows of attribute $s go to $t (inside the caller's transaction). */
function dae_move($m, $s, $t) {
    $ds = rows($m, "SELECT * FROM oc_dae_attribute WHERE attribute_id=$s");
    if ($ds) {
        if (!rows($m, "SELECT 1 FROM oc_dae_attribute WHERE attribute_id=$t")) q($m, "UPDATE oc_dae_attribute SET attribute_id=$t WHERE attribute_id=$s");
        else {
            $d = $ds[0];
            q($m, "UPDATE oc_dae_attribute SET view_catalog=GREATEST(view_catalog, " . (int)$d['view_catalog'] . "), view_product=GREATEST(view_product, " . (int)$d['view_product'] . "),
                   view_product_tab=GREATEST(view_product_tab, " . (int)$d['view_product_tab'] . ") WHERE attribute_id=$t");
            q($m, "DELETE FROM oc_dae_attribute WHERE attribute_id=$s");
        }
    }
    foreach (rows($m, "SELECT * FROM oc_dae_attribute_description WHERE attribute_id=$s") as $d) {
        $l = (int)$d['language_id'];
        $td = rows($m, "SELECT * FROM oc_dae_attribute_description WHERE attribute_id=$t AND language_id=$l");
        if (!$td) q($m, "UPDATE oc_dae_attribute_description SET attribute_id=$t WHERE attribute_id=$s AND language_id=$l");
        else {
            foreach (array('tooltip', 'short_name') as $f) if (trim((string)$td[0][$f]) === '' && trim((string)$d[$f]) !== '')
                q($m, "UPDATE oc_dae_attribute_description SET $f=" . e($m, $d[$f]) . " WHERE attribute_id=$t AND language_id=$l");
            q($m, "DELETE FROM oc_dae_attribute_description WHERE attribute_id=$s AND language_id=$l");
        }
    }
    $have = array();
    foreach (rows($m, "SELECT text FROM oc_dae_attribute_value_description WHERE attribute_id=$t AND language_id=2") as $r) $have[mb_strtolower(trim(oc_plain($r['text'])))] = true;
    foreach (rows($m, "SELECT v.attribute_value_id id, d.text FROM oc_dae_attribute_value v LEFT JOIN oc_dae_attribute_value_description d ON d.attribute_value_id=v.attribute_value_id AND d.language_id=2 WHERE v.attribute_id=$s") as $v) {
        $k = mb_strtolower(trim(oc_plain((string)$v['text'])));
        if (isset($have[$k])) { q($m, "DELETE FROM oc_dae_attribute_value_description WHERE attribute_value_id={$v['id']}"); q($m, "DELETE FROM oc_dae_attribute_value WHERE attribute_value_id={$v['id']}"); }
        else { q($m, "UPDATE oc_dae_attribute_value SET attribute_id=$t WHERE attribute_value_id={$v['id']}"); q($m, "UPDATE oc_dae_attribute_value_description SET attribute_id=$t WHERE attribute_value_id={$v['id']}"); $have[$k] = true; }
    }
    q($m, "INSERT IGNORE INTO oc_dae_category (category_id, attribute_id) SELECT category_id, $t FROM oc_dae_category WHERE attribute_id=$s");
    q($m, "DELETE FROM oc_dae_category WHERE attribute_id=$s");
    q($m, "INSERT INTO oc_dae_view_attribute_in_category (category_id, attribute_id) SELECT DISTINCT category_id, $t FROM oc_dae_view_attribute_in_category v
           WHERE attribute_id=$s AND NOT EXISTS (SELECT 1 FROM (SELECT category_id FROM oc_dae_view_attribute_in_category WHERE attribute_id=$t) x WHERE x.category_id=v.category_id)");
    q($m, "DELETE FROM oc_dae_view_attribute_in_category WHERE attribute_id=$s");
}

/** Same value written differently (owner 2026-12-19: "1.4" = "1,4"): case, spaces, hyphens, decimal point, Latin lookalikes. */
function val_norm($s) {
    $s = mb_strtolower(trim(oc_plain($s)));
    $s = preg_replace('/(\d)\.(\d)/u', '$1,$2', $s);
    $s = strtr($s, array('m' => 'м', 'a' => 'а', 'e' => 'е', 'o' => 'о', 'p' => 'р', 'c' => 'с', 'x' => 'х', 'k' => 'к', 'h' => 'н', 'b' => 'в', 't' => 'т', 'i' => 'і'));
    return trim(preg_replace('/[\s\-]+/u', ' ', $s));
}
/** Of two equal values keep the one with a decimal comma; otherwise the target's text ($b). */
function preferred($a, $b) {
    $ca = preg_match('/\d,\d/u', oc_plain($a)); $cb = preg_match('/\d,\d/u', oc_plain($b));
    return ($ca && !$cb) ? $a : $b;
}
