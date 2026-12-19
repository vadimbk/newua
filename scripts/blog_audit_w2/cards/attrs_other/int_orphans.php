<?php
// int_orphans.php <config> [--plan out.json] - INT cards absent from the feed: RU rows on attributes whose RU name is Ukrainian (X).
// For each X: twin T = group-8 attribute with a Russian RU name whose UK name matches X's name (normalised, units/case ignored).
// Lists X, twin, usage, and the RU texts that need a Russian translation (Cyrillic ones).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $d = fn($s) => html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
$k = fn($s) => preg_replace('/[\s,.:;()\/\'"-]+/u', '', mb_strtolower($d($s)));
$ukr = fn($s) => (bool)preg_match("/[іїєґІЇЄҐ']/u", $d($s));
$N = []; $r = $db->query("select d.attribute_id, d.language_id, d.name from oc_attribute_description d join oc_attribute a on a.attribute_id=d.attribute_id where a.attribute_group_id=8");
while ($x = $r->fetch_assoc()) $N[(int)$x['attribute_id']][(int)$x['language_id']] = $d($x['name']);
$byUk = []; foreach ($N as $a => $v) if (isset($v[2], $v[3]) && $v[2] !== '' && !$ukr($v[2]) && $v[3] !== '') $byUk[$k($v[3])][] = $a;
$r = $db->query("select pa.product_id, pa.attribute_id, pa.text from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id and pa.language_id=2 and pa.text<>'' join oc_attribute a on a.attribute_id=pa.attribute_id and a.attribute_group_id=8 where p.upc like 'INT-%' and p.status=1");
$X = []; $texts = [];
while ($x = $r->fetch_assoc()) { $a = (int)$x['attribute_id']; if (!$ukr($N[$a][2] ?? '') && !$ukr($x['text'])) continue;
  if (!$ukr($N[$a][2] ?? '')) continue;  // Russian-named attribute with a Ukrainian text: handled by the value table
  $X[$a]['cards'][] = (int)$x['product_id']; $t = $d($x['text']); if (preg_match('/[А-Яа-яІіЇїЄє]/u', $t)) $texts[$t] = 1; }
$nt = 0; foreach ($X as $a => $v) { $tw = $byUk[$k($N[$a][2])] ?? []; if (!$tw) $nt++;
  echo "$a\t{$N[$a][2]}\tuk=" . ($N[$a][3] ?? '-') . "\tcards=" . count($v['cards']) . "\ttwin=" . implode(',', array_slice($tw, 0, 3)) . ($tw ? ' [' . $N[$tw[0]][2] . ']' : '') . "\n"; }
echo "X attributes " . count($X) . ", without twin $nt, Cyrillic texts " . count($texts) . "\n";
if (in_array('--texts', $argv, true)) foreach (array_keys($texts) as $t) echo "T\t$t\n";
