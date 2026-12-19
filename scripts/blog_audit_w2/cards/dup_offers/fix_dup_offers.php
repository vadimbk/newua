<?php
// fix_dup_offers.php <config.php> <backup_dir> [--apply] - 2026-12-19, owner chose option (a) after the model panel
// (dups/panel/out.txt): the same model from two suppliers stays as two cards (DMPRO matches upc by prefix, so codes
// cannot share one card). Make it visible that it is the same model: mutual related products ("Pohozhie tovary" block)
// and an accurate name for 7790519 (UNI-T UT107+ is an automotive meter, not "universal").
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$PAIRS = [[7793977, 7788848], [7790519, 7788834], [869561, 879258]];
$NAME = [7790519 => [
  2 => [['Мультиметр универсальный Uni-T UT107+', 'Мультиметр автомобильный Uni-T UT107+']],
  3 => [['Uni-T UT107 +', 'Uni-T UT107+'], ['Мультиметр універсальний Uni-T UT107+', 'Мультиметр автомобільний Uni-T UT107+']],
]];
$backup = ['desc' => [], 'related' => []];
$upd = [];
foreach ($NAME as $id => $langs) foreach ($langs as $l => $pairs) {
  $x = $db->query("select product_id, language_id, name, meta_title from oc_product_description where product_id=$id and language_id=$l")->fetch_assoc();
  $backup['desc'][] = $x; $n = blog_render($x['name']); $t = blog_render($x['meta_title']);
  foreach ($pairs as [$o, $nn]) { $hit = substr_count($n, $o) + substr_count($t, $o);
    if ($hit < 1) { fwrite(STDERR, "$id/$l: '$o' not found\n"); exit(1); }
    $n = str_replace($o, $nn, $n); $t = str_replace($o, $nn, $t); }
  $upd[] = [$id, $l, $n, $t]; echo "$id/$l name: $n | title: $t\n";
}
$ins = [];
foreach ($PAIRS as [$a, $b]) foreach ([[$a, $b], [$b, $a]] as [$p, $r]) {
  $c = $db->query("select count(*) c from oc_product_related where product_id=$p and related_id=$r")->fetch_assoc()['c'];
  if ($c == 0) $ins[] = [$p, $r];
}
$r = $db->query("select * from oc_product_related where product_id in (7793977,7788848,7790519,7788834,869561,879258)");
while ($x = $r->fetch_assoc()) $backup['related'][] = $x;
echo "related to add: " . implode(' ', array_map(fn($x) => "$x[0]->$x[1]", $ins)) . "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/dup_offers_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) or exit(1);
echo "backup: $b\n";
$s = $db->prepare("update oc_product_description set name=?, meta_title=? where product_id=? and language_id=?");
foreach ($upd as [$id, $l, $n, $t]) { [$n, $t] = [blog_store($n), blog_store($t)]; $s->bind_param('ssii', $n, $t, $id, $l); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "name $id/$l failed\n"); exit(1); } }
$s = $db->prepare("insert into oc_product_related (product_id, related_id) values (?, ?)");
foreach ($ins as [$p, $rr]) { $s->bind_param('ii', $p, $rr); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "related $p->$rr failed\n"); exit(1); } }
echo "written\n";
