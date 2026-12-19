<?php
// fix_aida.php <config.php> <backup_dir> [--apply] - AIDA 858D++ 3283, 2026-12-19: first paragraph said "compressor in the gun handle"
// for a compressorless station (card photos: fan-type handle, two displays; sibling 858D+ on Rozetka: "fan in the handle", hot air
// 100-450 C, a296/dl/rz); the UK paragraph was machine-translated and lost "не" ("deforms plastic parts"). UK via AI Studio.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]]; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $e = fn($s) => htmlspecialchars(str_replace("'", '&#39;', $s), ENT_COMPAT, 'UTF-8');
$P[2] = explode("\t", trim(file_get_contents(__DIR__ . '/ru.tsv')), 2)[1];
preg_match('/^1\t(.*)$/m', file_get_contents(__DIR__ . '/uk_in.txt.out.txt'), $m); $P[3] = $m[1];
$rows = []; $n = 0;
foreach ([2, 3] as $l) { $r = $db->query("select * from oc_product_description where product_id=3283 and language_id=$l")->fetch_assoc(); $rows[$l] = $r;
  $new = $e('<p>' . $P[$l] . '</p>');
  if (strpos($r['description'], $new) !== false) { echo "$l already\n"; continue; }
  if (!preg_match('~<p>(<strong>Паяльн[^<]*AIDA.*?)</p>~s', htmlspecialchars_decode($r['description'], ENT_COMPAT), $mm)) exit("$l: no first p\n");
  $old = $e('<p>' . $mm[1] . '</p>'); if (substr_count($r['description'], $old) !== 1) exit("$l: old not unique\n");
  $rows[$l]['new'] = str_replace($old, $new, $r['description']); $n++; echo "$l ok\n"; }
echo "$n changes\n"; if (!$apply || !$n) { echo $apply ? "nothing\n" : "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/aida_card_before_' . date('Ymd_His') . '.json'; file_put_contents($b, json_encode($rows, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$st = $db->prepare("update oc_product_description set description=? where product_id=3283 and language_id=?");
foreach ($rows as $l => $r) if (isset($r['new'])) { $st->bind_param('si', $r['new'], $l); $st->execute(); }
echo "written\n";
$root = dirname(dirname($cfg)); $sf = "$root/storage/lscache_autopurge_state.json"; $lk = "$root/storage/lscache_autopurge.lock";
if (is_file($sf)) { $h = fopen($lk, 'c'); flock($h, LOCK_EX); $j = json_decode(file_get_contents($sf), true);
  if (is_array($j) && isset($j[3283])) { $j[3283] = 'invalidated'; file_put_contents($sf, json_encode($j)); echo "autopurge state invalidated\n"; }
  flock($h, LOCK_UN); fclose($h); }
