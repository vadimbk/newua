<?php
// onelang.php <config.php> <backup_dir> [--tr=<tsv>] [--apply]
// Group-8 card rows present in one language only (2026-12-19: old INTERTOOL cards not in the feed, 444 UK-only and
// 69 RU-only rows, so RU pages hid part of the specs). The missing language is filled:
//   copy  - the text has no letters that differ between RU and UK (numbers, "8-10", "1/2\"", Latin "SDS-plus");
//   dict  - the same attribute holds the same text on other cards in both languages (most frequent counterpart);
//   tr    - a translation from --tr (tsv: from_lang, text, translation; made via AI Studio);
//   todo  - written to <backup_dir>/onelang_todo.tsv for translation, nothing written for that row.
// Before that, group-8 attributes without a UK name (old imports: the RU name is Ukrainian, "Довжина, мм") and the
// attribute with swapped names ("Вага, кг" / "Вес, кг") go to the bilingual pair whose UK name matches; a card that
// already has that pair loses the duplicate row. Rows whose text is in the wrong language are listed, not filled.
require __DIR__ . '/dae_move.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_units.php';
require_once '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_common.php';
$o = array('apply' => false, 'tr' => '');
foreach (array_slice($argv, 3) as $a) { if ($a === '--apply') $o['apply'] = true; elseif (strpos($a, '--tr=') === 0) $o['tr'] = substr($a, 5); }
list(, $cfg, $bdir) = $argv; $bdir = rtrim($bdir, '/');
$m = db_connect($cfg, false);
$TR = array();
if ($o['tr'] !== '') foreach (array_slice(file($o['tr'], FILE_IGNORE_NEW_LINES), 1) as $x) { $c = explode("\t", $x); if (count($c) >= 3 && trim($c[2]) !== '') $TR[$c[0] . '|' . $c[1]] = $c[2]; }

/** RU/UK texts for a value of unknown language on attribute $t: neutral -> both, dictionary of $t, else null */
function both_langs($m, $t, $x) {
    if (!preg_match('/[\p{Cyrillic}]/u', $x)) return array($x, $x);
    foreach (array(3 => 2, 2 => 3) as $l => $ol) {
        $d = rows($m, "SELECT o.text, COUNT(*) n FROM oc_product_attribute pa JOIN oc_product_attribute o ON o.product_id=pa.product_id AND o.attribute_id=pa.attribute_id AND o.language_id=$ol
            WHERE pa.attribute_id=$t AND pa.language_id=$l AND pa.text=" . e($m, oc($x)) . " GROUP BY o.text ORDER BY n DESC LIMIT 1");
        if ($d) return $l === 3 ? array(oc_plain($d[0]['text']), $x) : array($x, oc_plain($d[0]['text']));
    }
    return null;
}
function is_uk_text($x) { return attr_lang_defect(2, $x) !== '' || preg_match("/[\p{Cyrillic}]['\x{2019}][\p{Cyrillic}]/u", $x); }
$plan = array(); $todo = array(); $wrong = array(); $how = array(); $opsA = array();
$stA = array('src_attrs' => 0, 'dup_dropped' => 0, 'moved' => 0, 'conflict' => 0, 'todo' => 0);
$idx = attr_index($m);
$src = array();
foreach (rows($m, "SELECT a.attribute_id id, r.name ru FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
    WHERE a.attribute_group_id=8 AND NOT EXISTS (SELECT 1 FROM oc_attribute_description u WHERE u.attribute_id=a.attribute_id AND u.language_id=3 AND u.name<>'')") as $r) {
    $k = attr_loose_key($r['ru']);
    foreach ($idx['names'] as $id => $nm) if ($id != $r['id'] && $nm['uk'] !== '' && $nm['ru'] !== '' && attr_loose_key($nm['uk']) === $k) { $src[(int)$r['id']] = $id; break; }
}
// swapped names: RU name is the UK name of another pair and UK name is its RU name
foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
    JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=8") as $r) {
    $t = attr_find($idx, $r['uk'], $r['ru'], false, $hw);
    // the less used attribute of the two is the defective one
    $used = function ($id) use ($m) { return (int)rows($m, "SELECT COUNT(*) n FROM oc_product_attribute WHERE attribute_id=" . (int)$id)[0]['n']; };
    if ($t && $t != $r['id'] && attr_key($r['ru']) !== attr_key($r['uk']) && $used($r['id']) < $used($t)) $src[(int)$r['id']] = $t;
}
foreach ($src as $s => $t) {
    $stA['src_attrs']++;
    foreach (rows($m, "SELECT DISTINCT product_id FROM oc_product_attribute WHERE attribute_id=$s") as $r) {
        $pid = (int)$r['product_id']; $L = array();
        foreach (rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$s") as $x) $L[(int)$x['language_id']] = oc_plain($x['text']);
        $x = isset($L[2]) ? $L[2] : (isset($L[3]) ? $L[3] : '');
        $have = array(); foreach (rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$t") as $y) $have[(int)$y['language_id']] = oc_plain($y['text']);
        if ($have) {
            $same = false; foreach ($have as $y) if (mb_strtolower(trim($y)) === mb_strtolower(trim($x)) || str_replace(',', '.', trim($y)) === str_replace(',', '.', trim($x))) $same = true;
            if ($same || trim($x) === '') { $opsA[] = array('drop', $pid, $s); $stA['dup_dropped']++; }
            // the bilingual pair on the card is the maintained one: the old one-language row goes (listed)
            else { $opsA[] = array('drop', $pid, $s); $stA['conflict']++; $wrong[] = "dropped, card keeps the pair: $pid #$s $x vs #$t " . implode(' / ', $have); }
            continue;
        }
        // "1,1 кг" into "Вес, кг" -> "1,1"
        $tn = rows($m, "SELECT name FROM oc_attribute_description WHERE attribute_id=$t AND language_id=2")[0]['name'];
        $vu = value_unit($x, 2); if ($vu !== null && $vu[1] !== '' && $vu[1] === name_unit($tn, 2)[1]) $x = $vu[0];
        $b = both_langs($m, $t, $x);
        if ($b === null) { $l = is_uk_text($x) ? 3 : 2; if (isset($TR["$l|$x"])) $b = $l === 3 ? array($TR["$l|$x"], $x) : array($x, $TR["$l|$x"]); }
        if ($b === null) { $stA['todo']++; $todo[(is_uk_text($x) ? 3 : 2) . "|$x"] = true; continue; }
        $opsA[] = array('move', $pid, $s, $t, $b[0], $b[1]); $stA['moved']++;
        if (count($how['A'] ?? array()) < 40) $how['A'][] = "$pid #$s -> #$t: $x => RU $b[0] | UK $b[1]";
    }
}
echo 'uk-less attributes: ', json_encode($stA), "\n";
if (!$o['apply']) q($m, 'START TRANSACTION');  // phase B must see phase A done; a dry run rolls back at the end
else {
    $b = "$bdir/onelang_before_" . $m->db_name . '_' . date('Ymd_His') . '.json';
    $ids = array_merge(array_keys($src), array_values($src));
    file_put_contents($b, json_encode(array('rows' => rows($m, "SELECT * FROM oc_product_attribute pa JOIN oc_attribute a ON a.attribute_id=pa.attribute_id AND a.attribute_group_id=8 WHERE pa.language_id IN (2,3) AND (pa.attribute_id IN (" . implode(',', $ids ?: array(0)) . ") OR EXISTS (SELECT 1 FROM oc_product_attribute x WHERE x.product_id=pa.product_id AND x.attribute_id=pa.attribute_id AND x.language_id<>pa.language_id AND x.language_id IN (2,3)) = 0)"),
        'attribute' => rows($m, "SELECT * FROM oc_attribute WHERE attribute_id IN (" . implode(',', array_keys($src) ?: array(0)) . ")"),
        'attribute_description' => rows($m, "SELECT * FROM oc_attribute_description WHERE attribute_id IN (" . implode(',', array_keys($src) ?: array(0)) . ")")), JSON_UNESCAPED_UNICODE)) or fail("cannot write $b");
    echo "backup: $b\n";
    q($m, 'START TRANSACTION');
}
try {
    foreach ($opsA as $op) {
        if ($op[0] === 'drop') { q($m, "DELETE FROM oc_product_attribute WHERE product_id=$op[1] AND attribute_id=$op[2]"); continue; }
        list(, $pid, $s, $t, $ru, $uk) = $op;
        q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ($pid, $t, 2, " . e($m, oc($ru)) . "), ($pid, $t, 3, " . e($m, oc($uk)) . ")");
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$s");
    }
    $del = 0;
    foreach ($src as $s => $t) if (!rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=$s LIMIT 1") && !rows($m, "SELECT 1 FROM oc_status WHERE attribute_id=$s OR name_attribute_id=$s")) {
        dae_move($m, $s, $t); q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$s"); q($m, "DELETE FROM oc_attribute WHERE attribute_id=$s"); $del++;
    }
    echo "uk-less attributes deleted: $del\n";
} catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }

$rows = rows($m, "SELECT pa.product_id, pa.attribute_id, MIN(pa.language_id) l, MIN(pa.text) t FROM oc_product_attribute pa
    JOIN oc_attribute a ON a.attribute_id=pa.attribute_id AND a.attribute_group_id=8 WHERE pa.language_id IN (2,3)
    GROUP BY pa.product_id, pa.attribute_id HAVING COUNT(DISTINCT pa.language_id)=1");
$st = array('rows' => count($rows), 'copy' => 0, 'dict' => 0, 'tr' => 0, 'todo' => 0, 'wrong_language' => 0);
foreach ($rows as $r) {
    $pid = (int)$r['product_id']; $aid = (int)$r['attribute_id']; $l = (int)$r['l']; $ol = $l === 2 ? 3 : 2;
    $t = oc_plain($r['t']);
    if (attr_lang_defect($l, $t) !== '') { $st['wrong_language']++; $wrong[] = "$pid #$aid lang $l: $t"; continue; }
    $new = null; $k = '';
    if (!preg_match('/[\p{Cyrillic}]/u', $t)) { $new = $t; $k = 'copy'; }
    if ($new === null) {
        // the same attribute first, then any attribute
        foreach (array("pa.attribute_id=$aid AND ", '') as $w) {
            $d = rows($m, "SELECT o.text, COUNT(*) n FROM oc_product_attribute pa JOIN oc_product_attribute o ON o.product_id=pa.product_id AND o.attribute_id=pa.attribute_id AND o.language_id=$ol
                WHERE {$w}pa.language_id=$l AND pa.text=" . e($m, $r['t']) . " GROUP BY o.text ORDER BY n DESC LIMIT 2");
            if ($d && (count($d) === 1 || $d[0]['n'] > $d[1]['n']) && attr_lang_defect($ol, oc_plain($d[0]['text'])) === '' && oc_plain($d[0]['text']) !== '') { $new = oc_plain($d[0]['text']); $k = 'dict'; break; }
        }
    }
    if ($new === null && isset($TR["$l|$t"])) { $new = $TR["$l|$t"]; $k = 'tr'; }
    if ($new === null) { $st['todo']++; $todo["$l|$t"] = true; continue; }
    $st[$k]++; $plan[] = array($pid, $aid, $ol, $new);
    if (count($how[$k] ?? array()) < 15) $how[$k][] = "$pid #$aid [$l] $t => [$ol] $new";
}
echo json_encode($st), "\n";
foreach ($how as $k => $list) { echo "$k:\n"; foreach ($list as $x) echo "  $x\n"; }
if ($wrong) { echo "listed:\n"; foreach (array_slice($wrong, 0, 30) as $x) echo "  $x\n"; }
if ($todo) {
    $f = "$bdir/onelang_todo_" . $m->db_name . '.tsv'; $out = "from_lang\ttext\ttranslation\n";
    foreach (array_keys($todo) as $x) { list($l, $t) = explode('|', $x, 2); $out .= "$l\t$t\t\n"; }
    file_put_contents($f, $out); echo "todo: $f (", count($todo), " distinct texts)\n";
}
if (!$o['apply']) { q($m, 'ROLLBACK'); echo "dry-run (rolled back)\n"; exit(0); }
try {
    foreach ($plan as $p) q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ($p[0], $p[1], $p[2], " . e($m, oc($p[3])) . ")");
    q($m, 'COMMIT');
} catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
echo "written: ", count($opsA), " uk-less ops, ", count($plan), " missing-language rows\n";
