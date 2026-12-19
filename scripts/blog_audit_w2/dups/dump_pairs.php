<?php
// dump_pairs.php <config> - blog articles for the duplicate-pair review: meta, views, H2/H3, plain text per language
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$slugs = ['kakoj-avtomobilnyj-invertor-vybrat', 'kakoj-preobrazovatel-napryazheniya-s-12-na-220-vybrat-dlya-doma'];
$ids = [323, 337, 262, 344, 233, 295, 128, 127, 250];
foreach ($slugs as $s) { $x = $db->query("select query from oc_seo_url where keyword='$s'")->fetch_assoc(); if ($x) $ids[] = (int)str_replace('blogarticle_id=', '', $x['query']); }
foreach ($ids as $id) {
  $a = $db->query("select a.blogarticle_id id, a.status, a.viewed, date(a.date_added) da from oc_oct_blogarticle a where a.blogarticle_id=$id")->fetch_assoc();
  if (!$a) { echo "== $id missing\n"; continue; }
  $r = $db->query("select language_id, name, meta_title, description from oc_oct_blogarticle_description where blogarticle_id=$id and language_id=2");
  $d = $r->fetch_assoc(); $h = blog_render($d['description']);
  $kw = $db->query("select keyword from oc_seo_url where query='blogarticle_id=$id' and language_id=2")->fetch_assoc()['keyword'] ?? '';
  preg_match_all('#<h([23])[^>]*>(.*?)</h\1>#su', $h, $m);
  file_put_contents("t_$id.txt", trim(preg_replace('/\s+/u', ' ', html_entity_decode(strip_tags($h), ENT_QUOTES, 'UTF-8'))));
  preg_match_all('#href="([^"]+)"#', $h, $hr);
  echo "== $id st={$a['status']} views={$a['viewed']} added={$a['da']} len=" . mb_strlen(strip_tags($h)) . " /$kw\n   H1: {$d['name']}\n   title: {$d['meta_title']}\n";
  foreach ($m[2] as $i => $t) echo "   h{$m[1][$i]}: " . strip_tags($t) . "\n";
  echo "   blog links: " . implode(' ', array_filter($hr[1], fn($u) => !preg_match('#^/(uk/)?[a-z0-9-]*(multimetr|invertor|kleshch|preobraz)?#', $u) || true)) . "\n";
}
