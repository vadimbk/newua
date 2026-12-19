<?php
// fix_pp150.php <config.php> <backup_dir> [--apply] - Hantek PP-150 7792906 RU: "Осцилограф..." (one л) -> "Осциллограф..." in name,
// meta_title, description (backlog of article 217, 2026-12-19). UK spelling "Осцилографічний" is correct and stays.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]]; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $r = $db->query("select * from oc_product_description where product_id=7792906 and language_id=2")->fetch_assoc();
$fix = fn($s) => preg_replace('/([Оо])сцилограф/u', '$1сциллограф', $s); $n = 0; $new = $r;
foreach (['name', 'meta_title', 'description'] as $f) { $c = preg_match_all('/[Оо]сцилограф/u', $r[$f]); echo "$f: $c\n"; $n += $c; $new[$f] = $fix($r[$f]); }
if (!$apply || !$n) { echo $apply ? "nothing\n" : "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/pp150_before_' . date('Ymd_His') . '.json'; file_put_contents($b, json_encode($r, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$st = $db->prepare("update oc_product_description set name=?, meta_title=?, description=? where product_id=7792906 and language_id=2");
$st->bind_param('sss', $new['name'], $new['meta_title'], $new['description']); $st->execute(); echo "written\n";
$root = dirname(dirname($cfg)); $sf = "$root/storage/lscache_autopurge_state.json"; $lk = "$root/storage/lscache_autopurge.lock";
if (is_file($sf)) { $h = fopen($lk, 'c'); flock($h, LOCK_EX); $j = json_decode(file_get_contents($sf), true);
  if (is_array($j) && isset($j[7792906])) { $j[7792906] = 'invalidated'; file_put_contents($sf, json_encode($j)); echo "autopurge invalidated\n"; } flock($h, LOCK_UN); fclose($h); }
