<?php
/**
 * Wrong numbers in the names of the Zhongdi cards (names.tsv, owner order 2026-12-21). lsphp74.
 *   apply    --config=<config.php> --journal=<file> [--dry-run]  - replaces the part of the name in the name, meta and tag fields, one transaction
 *   rollback --config=<config.php> --journal=<file>
 * URLs, descriptions, categories and prices are not touched.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
$FIELDS = array('name', 'meta_title', 'meta_description', 'meta_keyword', 'tag', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title');
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $dry = isset($o['dry-run']); $m = db_connect(need($o, 'config'), $dry); $jf = need($o, 'journal');
$put = function ($pid, $l, $set) use ($m) { $s = array(); foreach ($set as $k => $v) $s[] = "`$k`=" . e($m, $v); q($m, 'UPDATE oc_product_description SET ' . implode(', ', $s) . ' WHERE product_id=' . (int)$pid . ' AND language_id=' . (int)$l); };
if ($cmd === 'rollback') { $J = json_decode(file_get_contents($jf), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION'); foreach ($J as $r) $put($r['pid'], $r['lang'], $r['old']); q($m, 'COMMIT'); say(count($J) . ' rows rolled back'); exit; }
if ($cmd !== 'apply') fail('apply | rollback');
$J = array();
foreach (file(__DIR__ . '/names.tsv', FILE_IGNORE_NEW_LINES) as $line) { if ($line === '' || $line[0] === '#') continue; $c = explode("\t", $line); $pid = (int)$c[0];
    foreach (array(2 => array($c[1], $c[2]), 3 => array($c[3], $c[4])) as $l => $p) {
        $r = rows($m, 'SELECT `' . implode('`,`', $FIELDS) . "` FROM oc_product_description WHERE product_id=$pid AND language_id=$l"); if (!$r) fail("$pid/$l: no row"); $r = $r[0]; $old = $new = array();
        if (strpos($r['name'], $p[0]) === false) { if (strpos($r['name'], $p[1]) !== false) continue; fail("$pid/$l: \"$p[0]\" is not in the name \"$r[name]\""); }
        foreach ($FIELDS as $f) { $v = str_replace($p[0], $p[1], (string)$r[$f]);
            if ($f === 'tag') { $a = array_values(array_diff(preg_split('/[\s,()]+/u', mb_strtolower($p[0])), preg_split('/[\s,()]+/u', mb_strtolower($p[1])))); $b = array_values(array_diff(preg_split('/[\s,()]+/u', mb_strtolower($p[1])), preg_split('/[\s,()]+/u', mb_strtolower($p[0])))); // tags are single words
                if (count($a) === count($b)) foreach ($a as $i => $w) $v = preg_replace('/(?<![\w\-\/.])' . preg_quote($w, '/') . '(?![\w\-\/.])/u', $b[$i], $v); }
            if ($v !== (string)$r[$f]) { $old[$f] = $r[$f]; $new[$f] = $v; } }
        $J[] = array('pid' => $pid, 'lang' => $l, 'old' => $old, 'new' => $new); } }
if ($dry) { foreach ($J as $r) { say("$r[pid]/$r[lang] {$r['new']['name']} | " . implode(',', array_keys($r['new'])) . (isset($r['new']['tag']) ? " | " . $r['new']['tag'] : '')); } say(count($J) . ' rows, dry run'); exit; }
if (is_file($jf)) fail('the journal exists already'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) fail('journal not written');
q($m, 'START TRANSACTION'); foreach ($J as $r) $put($r['pid'], $r['lang'], $r['new']);
foreach ($J as $r) { $x = rows($m, 'SELECT `' . implode('`,`', array_keys($r['new'])) . "` FROM oc_product_description WHERE product_id=$r[pid] AND language_id=$r[lang]")[0]; if ($x != $r['new']) { q($m, 'ROLLBACK'); fail("$r[pid]/$r[lang] differs after the write"); } }
q($m, 'COMMIT'); say(count($J) . " rows, journal $jf");
