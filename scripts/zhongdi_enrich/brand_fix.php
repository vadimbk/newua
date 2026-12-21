<?php
/**
 * Another brand for one card (owner order 2026-12-21: 900740 is Bourya, not Zhongdi). lsphp74.
 *   apply    --config= --journal= --pid= --from=<brand> --to=<brand> [--dry-run]  - the brand must exist; its name is replaced in the meta and tag fields too
 *   rollback --config= --journal=
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
$F = array('name', 'meta_title', 'meta_description', 'meta_keyword', 'tag', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title');
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $dry = isset($o['dry-run']); $m = db_connect(need($o, 'config'), $dry); $jf = need($o, 'journal');
$put = function ($pid, $l, $set) use ($m) { $s = array(); foreach ($set as $k => $v) $s[] = "`$k`=" . e($m, $v); q($m, 'UPDATE oc_product_description SET ' . implode(', ', $s) . ' WHERE product_id=' . (int)$pid . ' AND language_id=' . (int)$l); };
if ($cmd === 'rollback') { $J = json_decode(file_get_contents($jf), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION'); q($m, "UPDATE oc_product SET manufacturer_id=" . (int)$J['old'] . " WHERE product_id=" . (int)$J['pid']); foreach ($J['rows'] as $l => $r) $put($J['pid'], $l, $r['old']); q($m, 'COMMIT'); say('rolled back'); exit; }
if ($cmd !== 'apply') fail('apply | rollback');
$pid = (int)need($o, 'pid'); $id = function ($n) use ($m) { $r = rows($m, 'SELECT manufacturer_id i FROM oc_manufacturer WHERE name=' . e($m, $n)); if (count($r) !== 1) fail("brand $n: " . count($r) . ' rows'); return (int)$r[0]['i']; };
$a = need($o, 'from'); $b = need($o, 'to'); $ia = $id($a); $ib = $id($b); $p = rows($m, "SELECT manufacturer_id i FROM oc_product WHERE product_id=$pid"); if (!$p || (int)$p[0]['i'] !== $ia) fail("$pid is not of the brand $a");
$J = array('pid' => $pid, 'old' => $ia, 'new' => $ib, 'rows' => array());
foreach (rows($m, 'SELECT language_id, `' . implode('`,`', $F) . "` FROM oc_product_description WHERE product_id=$pid") as $r) { $x = $y = array(); foreach ($F as $k) { $v = str_replace(array($a, mb_strtolower($a)), array($b, mb_strtolower($b)), (string)$r[$k]); if ($v !== (string)$r[$k]) { $x[$k] = $r[$k]; $y[$k] = $v; } } if ($y) $J['rows'][$r['language_id']] = array('old' => $x, 'new' => $y); }
say(json_encode($J, JSON_UNESCAPED_UNICODE)); if ($dry) exit; if (is_file($jf)) fail('the journal exists already'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) fail('journal not written');
q($m, 'START TRANSACTION'); q($m, "UPDATE oc_product SET manufacturer_id=$ib, date_modified=NOW() WHERE product_id=$pid AND manufacturer_id=$ia"); foreach ($J['rows'] as $l => $r) $put($pid, $l, $r['new']); q($m, 'COMMIT'); say("$pid: $a -> $b");
