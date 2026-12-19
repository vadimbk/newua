<?php
// apply_text_fix.php <config.php> <backup_dir> <text_fix.tsv> [--apply]
// Attribute texts in the wrong language, 2026-12-19: every row of language <lang> whose decoded text equals <old> gets <new>
// (TSV lang, old, new; translations checked through AI Studio). Exact matches only, all cards. Stored the admin way (oc()).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';
[$cfg, $bdir, $tsv] = [$argv[1], $argv[2], $argv[3]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $d = fn($s) => trim(html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'));
$M = []; foreach (array_slice(file($tsv, FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) === 3 && $c[1] !== $c[2]) $M[(int)$c[0]][$c[1]] = $c[2]; }
// a Ukrainian text being replaced in an RU row is first kept for the card's UK row when that row is missing or empty
$copy = [];
if (isset($M[2])) { $r = $db->query("select r.product_id, r.attribute_id, r.text from oc_product_attribute r left join oc_product_attribute u on u.product_id=r.product_id and u.attribute_id=r.attribute_id and u.language_id=3 where r.language_id=2 and r.text<>'' and (u.product_id is null or u.text='')");
  while ($x = $r->fetch_assoc()) { $t = $d($x['text']); if (isset($M[2][$t]) && preg_match("/[іїєґІЇЄҐ']/u", $t)) $copy[] = [(int)$x['product_id'], (int)$x['attribute_id'], $x['text']]; } }
echo count($copy), " UK rows to keep the original Ukrainian text\n";
$ops = []; $hit = [];
foreach ($M as $l => $map) {
  $r = $db->query("select product_id, attribute_id, text from oc_product_attribute where language_id=$l and text<>''");
  while ($x = $r->fetch_assoc()) { $t = $d($x['text']); if (!isset($map[$t])) continue;
    $ops[] = [(int)$x['product_id'], (int)$x['attribute_id'], $l, $x['text'], $map[$t]]; $hit["$l|$t"] = ($hit["$l|$t"] ?? 0) + 1; } }
foreach ($M as $l => $map) foreach ($map as $o => $n) printf("%s x%d: %s -> %s\n", $l, $hit["$l|$o"] ?? 0, mb_substr($o, 0, 50), mb_substr($n, 0, 50));
echo count($ops), " rows\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/attr_text_fix_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(array_map(fn($o) => ['product_id' => $o[0], 'attribute_id' => $o[1], 'language_id' => $o[2], 'text' => $o[3]], $ops), JSON_UNESCAPED_UNICODE)) or exit(1);
echo "backup: $b\n";
$c = $db->prepare("insert into oc_product_attribute (product_id, attribute_id, language_id, text) values (?, ?, 3, ?) on duplicate key update text=if(text='', values(text), text)");
foreach ($copy as [$p, $a, $t]) { $c->bind_param('iis', $p, $a, $t); $c->execute(); }
$s = $db->prepare("update oc_product_attribute set text=? where product_id=? and attribute_id=? and language_id=?");
foreach ($ops as [$p, $a, $l, , $n]) { $t = oc($n); $s->bind_param('siii', $t, $p, $a, $l); $s->execute(); }
echo "written: " . count($ops) . "\n";
