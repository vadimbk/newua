<?php
/**
 * Names of the Pro'sKit cards, 2026-12-21 (owner: "fix the names, the foreign brand and the duplicates on ls and prod"). lsphp74.
 *   apply    --config=<config.php> --journal=<file> [--dry-run]     - names_fix.tsv, names_text.tsv, names_attrs.tsv, brands; one transaction
 *   rollback --config=<config.php> --journal=<file> [--dry-run]
 * URLs, categories and prices are not touched. The duplicates are retired by scripts/masterclub/mc_dups.php.
 */
require_once __DIR__ . '/../lib/import_common.php';
$BRAND = array(7792607 => 895, 7792649 => 861, 869314 => 34, 869321 => 34); // Miniware, ST-series, the brand of the other C0504 gloves
$FIELDS = array('name', 'meta_title', 'meta_description', 'meta_keyword', 'tag', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title');
function tsv_rows($f) { $o = array(); foreach (file(__DIR__ . '/' . $f, FILE_IGNORE_NEW_LINES) as $l) if ($l !== '' && $l[0] !== '#') $o[] = explode("\t", $l); return $o; }
function plain2($s) { return oc_plain(oc_plain($s)); }
/** tags are single lower-case words: words of the old phrase leave, words of the new one come in their place */
function fix_tag($t, $a, $b) {
    $w = function ($s) { return array_values(array_filter(preg_split('/[\s,]+/u', mb_strtolower($s)), 'strlen')); }; $x = $w($a); $y = $w($b);
    $gone = array_values(array_diff($x, $y)); $come = array_values(array_diff($y, $x)); if (!$gone) return $t; $o = array();
    foreach (explode(',', $t) as $p) { $k = array(); foreach (explode(' ', trim($p)) as $q) { $i = array_search($q, $gone, true); if ($i === false) $k[] = $q; elseif (isset($come[$i])) $k[] = $come[$i]; } if ($k) $o[] = implode(' ', $k); }
    return implode(', ', array_unique($o));
}
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $dry = isset($o['dry-run']); $m = db_connect(need($o, 'config')); $jf = need($o, 'journal'); q($m, 'START TRANSACTION');
try {
    if ($cmd === 'rollback') { $J = json_decode((string)file_get_contents($jf), true); if (!$J || $J['db'] !== $m->db_name) throw new RuntimeException('journal of another DB');
        foreach ($J['desc'] as $r) foreach ($r['old'] as $f => $v) q($m, "UPDATE oc_product_description SET `$f`=" . e($m, $v) . " WHERE product_id=" . (int)$r['pid'] . " AND language_id=" . (int)$r['l']);
        foreach ($J['attrs'] as $r) { q($m, "DELETE FROM oc_product_attribute WHERE product_id=" . (int)$r['pid'] . " AND attribute_id=" . (int)$r['aid']); foreach ($r['old'] as $x) q($m, "INSERT INTO oc_product_attribute SET product_id=" . (int)$r['pid'] . ", attribute_id=" . (int)$r['aid'] . ", language_id=" . (int)$x['language_id'] . ", text=" . e($m, $x['text'])); }
        foreach ($J['brand'] as $p => $b) q($m, "UPDATE oc_product SET manufacturer_id=" . (int)$b . " WHERE product_id=" . (int)$p);
        q($m, $dry ? 'ROLLBACK' : 'COMMIT'); say($dry ? 'dry run' : 'rolled back'); exit; }
    if ($cmd !== 'apply') throw new RuntimeException('apply | rollback'); if (is_file($jf)) throw new RuntimeException("journal $jf exists");
    $J = array('db' => $m->db_name, 'desc' => array(), 'attrs' => array(), 'brand' => array()); $S = array(); $O = array();
    foreach (rows($m, "SELECT d.* FROM oc_product_description d JOIN oc_product p USING(product_id) WHERE p.manufacturer_id=14 AND d.language_id IN (2,3) FOR UPDATE") as $r) $S["$r[product_id]|$r[language_id]"] = $O["$r[product_id]|$r[language_id]"] = $r;
    foreach ($S as $k => $r) if (strpos($r['name'], '&') !== false) $S[$k]['name'] = oc(plain2($r['name'])); // "Pro&amp;#39;sKit" was shown as is
    foreach (tsv_rows('names_fix.tsv') as $c) foreach ($c[1] === '*' ? array(2, 3) : array((int)$c[1]) as $l) { $k = "$c[0]|$l"; if (!isset($S[$k])) throw new RuntimeException("$k: no card");
        if (mb_strpos(plain2($S[$k]['name']), $c[2]) === false) throw new RuntimeException("$k: '$c[2]' is not in the name '{$S[$k]['name']}'");
        foreach ($FIELDS as $f) { if ((string)$S[$k][$f] === '') continue; $v = plain2($S[$k][$f]); $n = str_replace($c[2], $c[3], $v);
            if ($n === $v && $f !== 'name') $n = str_replace(str_replace("Pro'sKit", 'Pro sKit', $c[2]), str_replace("Pro'sKit", 'Pro sKit', $c[3]), $v);
            if ($n === $v && $f === 'tag') $n = fix_tag($v, $c[2], $c[3]); if ($n !== $v) $S[$k][$f] = oc_fit($n, $f === 'tag' ? 60000 : 255); }
        $S[$k]['description'] = str_replace(oc($c[2]), oc($c[3]), $S[$k]['description']); }
    foreach (tsv_rows('names_text.tsv') as $c) { $k = "$c[0]|$c[1]"; if (mb_strpos($S[$k]['description'], $c[2]) === false) throw new RuntimeException("$k: '$c[2]' is not in the text"); $S[$k]['description'] = str_replace($c[2], $c[3], $S[$k]['description']); }
    $k = '7792607|3'; $S[$k]['meta_description'] = str_replace('Pro sKit SI-124B-60', 'Miniware TS101', $S[$k]['meta_description']); // the meta of another soldering iron
    foreach ($S as $k => $r) { $d = array(); foreach (array_merge($FIELDS, array('description')) as $f) if ($r[$f] !== $O[$k][$f]) $d[$f] = $r[$f]; if (!$d) continue; list($p, $l) = array_map('intval', explode('|', $k)); $set = array(); $old = array();
        foreach ($d as $f => $v) { $set[] = "`$f`=" . e($m, $v); $old[$f] = $O[$k][$f]; if ($f !== 'description') say("$p $l $f: {$O[$k][$f]}  ->  $v"); else say("$p $l text"); }
        q($m, 'UPDATE oc_product_description SET ' . implode(', ', $set) . " WHERE product_id=$p AND language_id=$l"); q($m, "UPDATE oc_product SET date_modified=NOW() WHERE product_id=$p"); $J['desc'][] = array('pid' => $p, 'l' => $l, 'old' => $old, 'new' => $d); }
    foreach (tsv_rows('names_attrs.tsv') as $c) { $p = (int)$c[0]; $a = rows($m, "SELECT DISTINCT pa.attribute_id id FROM oc_product_attribute pa JOIN oc_attribute_description d ON d.attribute_id=pa.attribute_id AND d.language_id=2 WHERE pa.product_id=$p AND d.name=" . e($m, oc($c[1])));
        if (count($a) !== 1) throw new RuntimeException("$p: attribute $c[1] found " . count($a) . ' times'); $id = (int)$a[0]['id'];
        $J['attrs'][] = array('pid' => $p, 'aid' => $id, 'old' => rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$p AND attribute_id=$id")); q($m, "DELETE FROM oc_product_attribute WHERE product_id=$p AND attribute_id=$id");
        if ($c[2] !== '-') foreach (array(2 => $c[2], 3 => $c[3]) as $l => $v) q($m, "INSERT INTO oc_product_attribute SET product_id=$p, attribute_id=$id, language_id=$l, text=" . e($m, oc($v))); say("$p $c[1] = $c[2] / $c[3]"); }
    foreach ($BRAND as $p => $b) { $r = rows($m, "SELECT manufacturer_id i FROM oc_product WHERE product_id=$p"); $J['brand'][$p] = (int)$r[0]['i']; q($m, "UPDATE oc_product SET manufacturer_id=$b, date_modified=NOW() WHERE product_id=$p"); say("$p brand $b"); }
    foreach ($J['desc'] as $r) { $x = rows($m, "SELECT * FROM oc_product_description WHERE product_id=$r[pid] AND language_id=$r[l]"); foreach ($r['new'] as $f => $v) if ($x[0][$f] !== $v) throw new RuntimeException("$r[pid] $f differs after the write"); }
    if ($dry) { q($m, 'ROLLBACK'); say('dry run: ' . count($J['desc']) . ' rows'); exit; }
    if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('no journal'); q($m, 'COMMIT'); say('committed: ' . count($J['desc']) . " rows, journal $jf");
} catch (Exception $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
