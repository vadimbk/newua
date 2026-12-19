<?php
// units_merge.php <config.php> <backup_dir> pairs|move [--apply] [--show=N]
// Group-8 attributes that differ only by the unit in the name, 2026-12-19 (owner: "слей атрибуты с единицами").
// Name = "<base>, <unit>" or "<base> (<unit>)"; the unit is recognised per language by UNITS below (RU "год" = year,
// UK "год" = hours), otherwise the name has no unit ("Габариты (ВхШхГ)" is not a unit).
//  pairs: writes <backup_dir>/unit_pairs.tsv (source_id, target_id) for attributes with the same base and the same unit
//         written differently ("мес." / "месяцев", "шт" / "ед."): merge them with merge_dups.php --pairs (values are numbers).
//  move:  a unit-less attribute ("Гарантия") with unit siblings ("Гарантия, мес.", "Гарантия, года"): each card value
//         whose RU and UK texts end with a recognised unit of one sibling class ("12 месяцев" / "12 місяців") moves to that
//         sibling without the unit ("12"); a plain number moves only to a count sibling ("шт"/"ед."). Other
//         values stay. A card that already has the sibling: same number -> the unit-less row is dropped, other -> stays.
//         A unit-less attribute left without rows is deleted (not when an oc_status sticker uses it), its DAE rows move.
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_common.php';
require __DIR__ . '/dae_move.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_units.php';
$o = array('apply' => false, 'show' => 0);
foreach (array_slice($argv, 4) as $a) { if ($a === '--apply') $o['apply'] = true; elseif (preg_match('/^--show=(\d+)$/', $a, $mm)) $o['show'] = (int)$mm[1]; }
list(, $cfg, $bdir, $cmd) = $argv;

$m = db_connect($cfg, !$o['apply']);
$A = array();
foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk, (SELECT COUNT(DISTINCT product_id) FROM oc_product_attribute pa WHERE pa.attribute_id=a.attribute_id) cards
    FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
    JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=8") as $r) {
    list($br, $cr) = name_unit($r['ru'], 2); list($bu, $cu) = name_unit($r['uk'], 3);
    if ($cr !== $cu) continue;  // RU and UK name disagree on the unit: leave alone
    $r['base'] = attr_key($br) . '|' . attr_loose_key($bu); $r['unit'] = $cr; $r['cards'] = (int)$r['cards'];
    $A[(int)$r['id']] = $r;
}
$by = array(); foreach ($A as $id => $r) $by[$r['base']][$r['unit']][] = $id;
$ref = array(); foreach (rows($m, "SELECT attribute_id a, name_attribute_id b FROM oc_status") as $r) { $ref[(int)$r['a']] = true; $ref[(int)$r['b']] = true; }
$main = function ($ids) use ($A, $ref) { usort($ids, function ($x, $y) use ($A, $ref) { return array(isset($ref[$y]) ? 1 : 0, $A[$y]['cards'], -$y) <=> array(isset($ref[$x]) ? 1 : 0, $A[$x]['cards'], -$x); }); return $ids[0]; };

if ($cmd === 'pairs') {
    $out = "source_id\ttarget_id\tsource\ttarget\n"; $n = 0;
    foreach ($by as $b => $U) foreach ($U as $c => $ids) {
        if ($c === '' || count($ids) < 2) continue;
        $t = $main($ids);
        foreach ($ids as $s) if ($s !== $t && !isset($ref[$s])) { $out .= "$s\t$t\t" . oc_plain($A[$s]['ru']) . ' / ' . oc_plain($A[$s]['uk']) . "\t" . oc_plain($A[$t]['ru']) . ' / ' . oc_plain($A[$t]['uk']) . "\n"; $n++; }
    }
    file_put_contents(rtrim($bdir, '/') . '/unit_pairs.tsv', $out) or fail('cannot write pairs');
    echo "same-unit pairs: $n -> " . rtrim($bdir, '/') . "/unit_pairs.tsv\n";
    exit(0);
}
if ($cmd !== 'move') fail('command: pairs | move');

$st = array('unitless_attrs' => 0, 'rows_seen' => 0, 'moved' => 0, 'dropped_same' => 0, 'stay_no_unit_parse' => 0, 'stay_ambiguous_number' => 0,
            'stay_no_sibling_for_unit' => 0, 'stay_conflict' => 0, 'stay_ru_uk_disagree' => 0, 'attributes_deleted' => 0);
$flow = array(); $ops = array(); $del = array(); $dae_to = array(); $stay_samples = array(); $per = array();
foreach ($by as $b => $U) {
    if (!isset($U['']) || count($U) < 2) continue;
    $sib = array(); foreach ($U as $c => $ids) if ($c !== '') $sib[$c] = $main($ids);
    foreach ($U[''] as $p) {
        if (!$A[$p]['cards']) continue;
        $st['unitless_attrs']++;
        $rows = array(); foreach (rows($m, "SELECT product_id, language_id, text FROM oc_product_attribute WHERE attribute_id=$p AND language_id IN (2,3)") as $r) $rows[$r['product_id']][$r['language_id']] = $r['text'];
        $left = 0; $moved_to = array();
        foreach ($rows as $pid => $L) {
            $st['rows_seen']++;
            $ru = isset($L[2]) ? $L[2] : ''; $uk = isset($L[3]) ? $L[3] : '';
            $vr = value_unit($ru, 2); $vu = value_unit($uk, 3);
            $why = '';
            if ($vr === null || $vu === null) $why = 'stay_no_unit_parse';
            elseif ($vr[1] !== $vu[1] || num_norm($vr[0]) !== num_norm($vu[0])) $why = 'stay_ru_uk_disagree';
            else {
                $c = $vr[1];
                // a plain number goes only to a count sibling ("шт"/"ед."): for other units the review found wrong guesses
                // ("Длина лески" 2500 into ", м", "Регулятор момента" 17+1 into ", нм")
                if ($c === '') { if (isset($sib['pcs'])) $c = 'pcs'; else $why = 'stay_ambiguous_number'; }
                if ($why === '' && !isset($sib[$c])) $why = 'stay_no_sibling_for_unit';
            }
            if ($why !== '') { $st[$why]++; $left++; if (count($stay_samples[$why] ?? array()) < 12) $stay_samples[$why][] = "#$p " . oc_plain($A[$p]['ru']) . ": " . oc_plain($ru) . ' / ' . oc_plain($uk); continue; }
            $t = $sib[$c];
            $tt = rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$t AND language_id IN (2,3)");
            if ($tt) {
                $same = true; foreach ($tt as $r) if (num_norm(oc_plain($r['text'])) !== num_norm($vr[0])) $same = false;
                if ($same) { $ops[] = array('drop', $pid, $p); $st['dropped_same']++; $moved_to[$t] = ($moved_to[$t] ?? 0) + 1; }
                else { $st['stay_conflict']++; $left++; if (count($stay_samples['stay_conflict'] ?? array()) < 12) $stay_samples['stay_conflict'][] = "$pid #$p " . oc_plain($ru) . " vs #$t " . oc_plain($tt[0]['text']); }
                continue;
            }
            $ops[] = array('move', $pid, $p, $t, $vr[0], $vu[0]); $st['moved']++; $moved_to[$t] = ($moved_to[$t] ?? 0) + 1;
            $fk = "#$p " . oc_plain($A[$p]['ru']) . ' -> #' . $t . ' ' . oc_plain($A[$t]['ru']) . ($vr[1] === '' ? '  [plain number]' : '');
            $flow[$fk][] = oc_plain($ru);
        }
        $per[] = array($p, count($rows), count($rows) - $left);
        if (!$left && !isset($ref[$p])) { $del[] = $p; arsort($moved_to); $dae_to[$p] = key($moved_to); $st['attributes_deleted']++; }
    }
}
echo json_encode($st), "\n";
foreach ($stay_samples as $k => $list) { echo "$k:\n"; foreach ($list as $s) echo "  $s\n"; }
usort($per, function ($x, $y) { return $y[1] <=> $x[1]; });
foreach (array_slice($per, 0, $o['show']) as $x) echo "  #{$x[0]} ", oc_plain($A[$x[0]]['ru']), ": rows {$x[1]}, moved/dropped {$x[2]}\n";
if ($o['show']) { uasort($flow, function ($x, $y) { return count($y) <=> count($x); });
    foreach ($flow as $k => $v) echo '  ', count($v), " $k :: ", implode(' | ', array_slice(array_unique($v), 0, 5)), "\n"; }
if (!$o['apply']) { echo "dry-run\n"; exit(0); }

$ids = array_unique(array_merge(array_column($ops, 2), array_filter(array_column($ops, 3))));
$bk = array('product_attribute' => rows($m, "SELECT * FROM oc_product_attribute WHERE attribute_id IN (" . implode(',', $ids) . ")"),
            'attribute' => $del ? rows($m, "SELECT * FROM oc_attribute WHERE attribute_id IN (" . implode(',', $del) . ")") : array(),
            'attribute_description' => $del ? rows($m, "SELECT * FROM oc_attribute_description WHERE attribute_id IN (" . implode(',', $del) . ")") : array(), 'dae' => array());
foreach (array('oc_dae_attribute', 'oc_dae_attribute_description', 'oc_dae_attribute_value', 'oc_dae_attribute_value_description', 'oc_dae_category', 'oc_dae_view_attribute_in_category') as $tb)
    $bk['dae'][$tb] = rows($m, "SELECT * FROM $tb WHERE attribute_id IN (" . implode(',', $ids) . ")");
$b = rtrim($bdir, '/') . '/attr_units_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or fail("cannot write $b");
echo "backup: $b (", count($bk['product_attribute']), " rows)\n";
q($m, 'START TRANSACTION');
try {
    foreach ($ops as $op) {
        if ($op[0] === 'drop') { q($m, "DELETE FROM oc_product_attribute WHERE product_id={$op[1]} AND attribute_id={$op[2]}"); continue; }
        list(, $pid, $p, $t, $ru, $uk) = $op;
        q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ($pid, $t, 2, " . e($m, oc($ru)) . "), ($pid, $t, 3, " . e($m, oc($uk)) . ")");
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$p AND language_id IN (2,3)");
        q($m, "UPDATE oc_product_attribute SET attribute_id=$t WHERE product_id=$pid AND attribute_id=$p");  // other languages, if any
    }
    foreach ($del as $p) {
        if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=$p LIMIT 1")) throw new RuntimeException("attribute $p still has rows");
        dae_move($m, $p, $dae_to[$p]);
        q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$p"); q($m, "DELETE FROM oc_attribute WHERE attribute_id=$p");
    }
    q($m, 'COMMIT');
} catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
echo "written: ops=", count($ops), " attributes deleted=", count($del), "\n";
