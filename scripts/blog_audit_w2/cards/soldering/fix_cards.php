<?php
// fix_cards.php <config.php> <backup_dir> [--apply] - soldering station cards, 2026-12-19 (owner: "посмотри и исправь если нужно"):
// 895796 YIHUA 852: "компрессорный фен" -> "турбинный фен" (YIHUA 852/852D/852D+ series page: brushless fan, 120 L/min; card photo
//   shows a fan-type handle); fan type line added; UK "Питома потужність" -> "Споживана потужність". URL kept.
// 470 LUKEY 852D+FAN: "for soldering plastic pipes" removed (Lukey manual: mounting/dismounting components). Pump type "turbine"
//   kept: card photo shows the fan-in-handle gun (psgsm sheet "diaphragm pump" is copied from 852D+).
// Exact replacements on the stored (entity-encoded) strings; UK strings checked through AI Studio.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]]; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $e = fn($s) => htmlspecialchars($s, ENT_COMPAT, 'UTF-8');
$R = [
 [895796, 2, ['name', 'meta_title', 'meta_description'], 'компрессорный фен', 'турбинный фен'],
 [895796, 2, ['tag'], '(паяльник+компрессорный, фен)', '(паяльник+турбинный, фен)'],
 [895796, 2, ['description'], $e("Диапазон раб. температур фена: 100&deg;-450&deg;С</li>"), $e("Диапазон раб. температур фена: 100&deg;-450&deg;С</li>\n\t<li>Тип фена: турбинный (бесщеточный вентилятор), по данным YIHUA - поток до 120 л/мин</li>")],
 [895796, 3, ['name', 'meta_title', 'meta_description'], 'компресорний фен', 'турбінний фен'],
 [895796, 3, ['tag'], '(паяльник + компресорний, фен)', '(паяльник + турбінний, фен)'],
 [895796, 3, ['description'], $e("Діапазон раб. температур фена: 100 &deg; -450 &deg; С</li>"), $e("Діапазон раб. температур фена: 100 &deg; -450 &deg; С</li>\n\t<li>Тип фена: турбінний (безщітковий вентилятор), за даними YIHUA - потік до 120 л/хв</li>")],
 [895796, 3, ['description'], $e('Питома потужність: 700 Вт'), $e('Споживана потужність: 700 Вт')],
 [470, 2, ['description'], 'для пайки пластиковых труб, термоусаживания', 'для термоусаживания'],
 [470, 3, ['description'], 'для пайки пластикових труб, термоусаджування', 'для термоусаджування'],
];
$rows = []; foreach ([470, 895796] as $id) foreach ([2, 3] as $l) $rows["$id|$l"] = $db->query("select * from oc_product_description where product_id=$id and language_id=$l")->fetch_assoc();
$bk = $rows; $n = 0;
foreach ($R as [$id, $l, $fields, $o, $nw]) foreach ($fields as $f) {
  $s = $rows["$id|$l"][$f]; if (strpos($s, $nw) !== false) { echo "$id/$l/$f already\n"; continue; }
  $c = substr_count($s, $o); if ($c !== 1) exit("$id/$l/$f: count $c for: $o\n");
  $rows["$id|$l"][$f] = str_replace($o, $nw, $s); $n++; echo "$id/$l/$f: ok\n"; }
echo "$n changes\n"; if (!$apply || !$n) { echo $apply ? "nothing\n" : "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/soldering_cards_before_' . date('Ymd_His') . '.json'; file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$st = $db->prepare("update oc_product_description set name=?, description=?, meta_title=?, meta_description=?, tag=? where product_id=? and language_id=?");
foreach ($rows as $k => $r) { [$id, $l] = array_map('intval', explode('|', $k)); $st->bind_param('sssssii', $r['name'], $r['description'], $r['meta_title'], $r['meta_description'], $r['tag'], $id, $l); $st->execute(); }
echo "written\n";
// cache: invalidate the autopurge snapshot hashes (prod has the module; ls has no state file), as in cards/shifted/fix_shifted.php
$root = dirname(dirname($cfg)); $sf = "$root/storage/lscache_autopurge_state.json"; $lk = "$root/storage/lscache_autopurge.lock";
if (is_file($sf)) { $h = fopen($lk, 'c'); flock($h, LOCK_EX); $j = json_decode(file_get_contents($sf), true);
  if (is_array($j)) { foreach ([470, 895796] as $id) if (isset($j[$id])) $j[$id] = 'invalidated'; file_put_contents($sf, json_encode($j)); echo "autopurge state invalidated\n"; }
  flock($h, LOCK_UN); fclose($h); } else echo "no autopurge state\n";
