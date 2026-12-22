<?php
/**
 * STANLEY: wrong names, gallery photos of another product, duplicate cards (owner 2026-12-22). lsphp74.
 *   plan     --config=<config.php>                  - read only
 *   apply    --config=<config.php> --save=<dir>     - one transaction, journal before_names_<db>_<time>.json, read back before the commit
 *   rollback --config=<config.php> --journal=<file>
 * name_fix.tsv: replacements in the name; meta_title and meta_description repeat the name and follow it, tags get the same replacement.
 * photo_drop.tsv: rows of oc_product_image. dups.tsv: status 0, upc with the prefix 1, SEO keywords -> 301 to the keeper. Prices, stock and categories are never touched.
 */
require_once __DIR__ . '/../lib/attr_common.php';
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $m = db_connect(need($o, 'config'), $cmd === 'plan');
$tsv = function ($f) { $r = array(); foreach (file(__DIR__ . "/$f") as $l) if (trim($l) !== '' && $l[0] !== '#') $r[] = explode("\t", rtrim($l, "\r\n")); return $r; };
$put = function ($t, $row) use ($m) { $s = array(); foreach ($row as $k => $v) $s[] = "`$k`=" . ($v === null ? 'NULL' : e($m, $v)); q($m, "INSERT INTO $t SET " . implode(', ', $s)); };
$F = array('name', 'meta_title', 'meta_description', 'tag');
if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal');
    q($m, 'START TRANSACTION');
    foreach ($J['names'] as $r) { $s = array(); foreach ($F as $f) $s[] = "$f=" . e($m, $r[$f]); q($m, 'UPDATE oc_product_description SET ' . implode(', ', $s) . ' WHERE product_id=' . (int)$r['product_id'] . ' AND language_id=' . (int)$r['language_id']); }
    foreach ($J['photos'] as $r) $put('oc_product_image', $r);
    foreach ($J['dups'] as $d) { q($m, 'UPDATE oc_product SET status=' . (int)$d['status'] . ', upc=' . e($m, $d['upc']) . ' WHERE product_id=' . (int)$d['product_id']);
        foreach ($d['seo'] as $r) { q($m, 'DELETE FROM oc_seo_url_generator_redirects WHERE seo_url_old=' . e($m, $r['keyword']) . ' AND language_id=' . (int)$r['language_id'] . ' AND query=' . e($m, 'product_id=' . (int)$d['keeper'])); $put('oc_seo_url', $r); }
        foreach ($d['chain'] as $r) q($m, 'UPDATE oc_seo_url_generator_redirects SET seo_url_actual=' . e($m, $r['seo_url_actual']) . ', query=' . e($m, $r['query']) . ' WHERE seo_url_id=' . (int)$r['seo_url_id']); }
    q($m, 'COMMIT'); say('rolled back'); exit;
}
if ($cmd !== 'plan' && $cmd !== 'apply') fail('plan | apply | rollback');
$META = array('877823/3' => array('х 6,5 мм', 'х 6,35 мм'), '877659/3' => array('60ед', '61од')); // meta written unlike the name
$ap = $cmd === 'apply'; if ($ap) { $dir = need($o, 'save'); q($m, 'START TRANSACTION'); }
$J = array('names' => array(), 'photos' => array(), 'dups' => array()); $E = array(); $new = array(); $n = array('names' => 0, 'photos' => 0, 'dups' => 0, 'redirects' => 0);
$enc = function ($s) { return htmlspecialchars($s, ENT_COMPAT, 'UTF-8'); };
foreach ($tsv('name_fix.tsv') as $r) { $E[$r[0]][2][] = array($enc($r[1]), $enc($r[2])); $E[$r[0]][3][] = isset($r[4]) ? array($enc($r[3]), $enc($r[4])) : array($enc($r[1]), $enc($r[2])); }
foreach ($E as $pid => $ls) foreach ($ls as $l => $ed) {
    $r = rows($m, 'SELECT product_id, language_id, ' . implode(', ', $F) . " FROM oc_product_description WHERE product_id=" . (int)$pid . " AND language_id=$l"); if (!$r) fail("$pid/$l: no row"); $r = $r[0]; $w = $r; $done = 0;
    foreach ($ed as $x) { if ($x[0] === $x[1] || (strpos($x[1], $x[0]) !== false && strpos($w['name'], $x[1]) !== false)) { $done++; continue; } if (substr_count($w['name'], $x[0]) !== 1) { if (strpos($w['name'], $x[1]) !== false) { $done++; continue; } fail("$pid/$l: '$x[0]' is not once in '$w[name]'"); } $w['name'] = str_replace($x[0], $x[1], $w['name']); $w['tag'] = str_replace(mb_strtolower($x[0]), mb_strtolower($x[1]), $w['tag']); }
    if ($w['name'] === $r['name']) continue;
    foreach (array('meta_title', 'meta_description') as $f) { $w[$f] = str_replace($r['name'], $w['name'], $r[$f]); if ($w[$f] === $r[$f] && $r[$f] !== '') { foreach ($ed as $x) $w[$f] = str_replace($x[0], $x[1], $w[$f]); if (isset($META["$pid/$l"])) $w[$f] = str_replace($META["$pid/$l"][0], $META["$pid/$l"][1], $w[$f]); if ($w[$f] === $r[$f]) say("  note $pid/$l: $f does not repeat the name: " . mb_substr($r[$f], 0, 110)); } }
    if (!$ap) say("$pid/$l $r[name]\n      -> $w[name]"); $J['names'][] = $r; $new[] = $w; $n['names']++;
}
if ($ap) foreach ($new as $w) { $s = array(); foreach ($F as $f) $s[] = "$f=" . e($m, $w[$f]); q($m, 'UPDATE oc_product_description SET ' . implode(', ', $s) . ' WHERE product_id=' . (int)$w['product_id'] . ' AND language_id=' . (int)$w['language_id']); }
foreach ($tsv('photo_drop.tsv') as $r) foreach (rows($m, 'SELECT * FROM oc_product_image WHERE product_id=' . (int)$r[0] . ' AND image=' . e($m, $r[1])) as $x) { $J['photos'][] = $x; $n['photos']++; if (rows($m, 'SELECT image FROM oc_product WHERE product_id=' . (int)$r[0])[0]['image'] === $r[1]) fail("$r[0]: this photo is the main one"); if ($ap) q($m, 'DELETE FROM oc_product_image WHERE product_image_id=' . (int)$x['product_image_id']); }
foreach ($tsv('dups.tsv') as $r) { list($d, $k) = array((int)$r[0], (int)$r[1]);
    $a = rows($m, "SELECT product_id, status, upc, mpn, quantity FROM oc_product WHERE product_id=$d")[0]; $b = rows($m, "SELECT status, upc, mpn, quantity FROM oc_product WHERE product_id=$k")[0];
    if ((int)$a['status'] === 0 && $a['upc'][0] === '1' && !rows($m, "SELECT 1 x FROM oc_seo_url WHERE query='product_id=$d'")) continue;
    if ((int)$b['status'] !== 1 || $a['mpn'] !== $b['mpn'] || $a['mpn'] === '') fail("$d/$k: keeper off or another article"); if (rows($m, 'SELECT 1 x FROM oc_product WHERE upc=' . e($m, '1' . $a['upc']))) fail("$d: upc 1$a[upc] exists");
    $seo = rows($m, "SELECT * FROM oc_seo_url WHERE query='product_id=$d'"); $chain = array(); $n['dups']++;
    foreach ($seo as $s) { $t = rows($m, "SELECT keyword FROM oc_seo_url WHERE query='product_id=$k' AND store_id=" . (int)$s['store_id'] . ' AND language_id=' . (int)$s['language_id']); if (count($t) !== 1) fail("$k: no single keyword for language $s[language_id]"); $t = $t[0]['keyword'];
        if (rows($m, 'SELECT 1 x FROM oc_seo_url_generator_redirects WHERE seo_url_old=' . e($m, $s['keyword']) . ' AND language_id=' . (int)$s['language_id'] . ' AND store_id=' . (int)$s['store_id'])) fail("$d: redirect of $s[keyword] exists");
        foreach (rows($m, 'SELECT * FROM oc_seo_url_generator_redirects WHERE seo_url_actual=' . e($m, $s['keyword']) . ' AND language_id=' . (int)$s['language_id']) as $c) { $chain[] = $c; if ($ap) q($m, 'UPDATE oc_seo_url_generator_redirects SET seo_url_actual=' . e($m, $t) . ', query=' . e($m, "product_id=$k") . ' WHERE seo_url_id=' . (int)$c['seo_url_id']); }
        $n['redirects']++; if ($ap) $put('oc_seo_url_generator_redirects', array('store_id' => $s['store_id'], 'language_id' => $s['language_id'], 'seo_url_old' => $s['keyword'], 'seo_url_actual' => $t, 'query' => "product_id=$k")); else say("  301 $s[keyword] -> $t"); }
    $J['dups'][] = array('product_id' => $d, 'keeper' => $k, 'status' => $a['status'], 'upc' => $a['upc'], 'seo' => $seo, 'chain' => $chain);
    if ($ap) { q($m, "DELETE FROM oc_seo_url WHERE query='product_id=$d'"); q($m, 'UPDATE oc_product SET status=0, upc=' . e($m, '1' . $a['upc']) . " WHERE product_id=$d"); } else say("dup $d $a[upc] q$a[quantity] -> $k $b[upc] q$b[quantity], chain " . count($chain));
}
if ($ap) {
    foreach ($new as $w) if (rows($m, 'SELECT name FROM oc_product_description WHERE product_id=' . (int)$w['product_id'] . ' AND language_id=' . (int)$w['language_id'])[0]['name'] !== $w['name']) { q($m, 'ROLLBACK'); fail("$w[product_id]: name differs after the write"); }
    $jf = "$dir/before_names_{$m->db_name}_" . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) { q($m, 'ROLLBACK'); fail('journal not written'); } q($m, 'COMMIT'); say("journal $jf");
}
say($m->db_name . ' ' . $cmd . ' ' . json_encode($n));
