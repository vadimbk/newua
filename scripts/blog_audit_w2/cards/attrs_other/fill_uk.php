<?php
// fill_uk.php <config.php> <backup_dir> <values.tsv>[,<values2.tsv>..] [--apply]
// Non-Intertool cards, 2026-12-19: an attribute with RU text and a missing or empty UK row gets a UK text:
// the RU text as stored when it has no Cyrillic (numbers, units in Latin, codes), otherwise the dictionary translation
// (TSV ru, attribute_names, count, uk; ru = decoded text with TAB/newlines as spaces). Untranslated values are skipped and listed.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';
[$cfg, $bdir, $files] = [$argv[1], $argv[2], explode(',', $argv[3])];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$norm = fn($s) => str_replace(["\t", "\n", "\r"], ' ', html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'));
$D = [];
foreach ($files as $f) { $L = file($f, FILE_IGNORE_NEW_LINES); array_shift($L);
  foreach ($L as $l) { $c = explode("\t", $l); if (count($c) >= 4 && $c[3] !== '') $D[$c[0]] = $c[3]; } }
// fallback: same value in another case or with e instead of yo; the first letter's case follows the source
$fold = fn($s) => str_replace('ё', 'е', mb_strtolower(trim($s)));
$DL = []; foreach ($D as $k => $v) $DL[$fold($k)] = $v;
$lookup = function ($ru) use ($D, $DL, $fold) { if (isset($D[$ru])) return $D[$ru]; $v = $DL[$fold($ru)] ?? null; if ($v === null) return null;
  $f = mb_substr($ru, 0, 1); $v1 = mb_substr($v, 0, 1);
  return (mb_strtoupper($f) === $f ? mb_strtoupper($v1) : mb_strtolower($v1)) . mb_substr($v, 1); };
$r = $db->query("select r.product_id, r.attribute_id, r.text, u.text ut, u.product_id has_uk from oc_product p join oc_product_attribute r on r.product_id=p.product_id and r.language_id=2 and r.text<>'' join oc_attribute a on a.attribute_id=r.attribute_id left join oc_product_attribute u on u.product_id=r.product_id and u.attribute_id=r.attribute_id and u.language_id=3 where p.upc not like 'INT-%' and (u.product_id is null or u.text='')");
$ops = []; $st = ['copied' => 0, 'translated' => 0, 'inserted' => 0, 'updated' => 0, 'no_translation' => 0]; $miss = [];
while ($x = $r->fetch_assoc()) { $ru = $norm($x['text']);
  if (!preg_match('/[А-Яа-яЁёІіЇїЄєҐґ]/u', $ru)) { $uk = $x['text']; $st['copied']++; }
  elseif (($t = $lookup($ru)) !== null) { $uk = oc($t); $st['translated']++; }
  else { $st['no_translation']++; $miss[$ru] = ($miss[$ru] ?? 0) + 1; continue; }
  $x['has_uk'] ? $st['updated']++ : $st['inserted']++;
  $ops[] = [(int)$x['product_id'], (int)$x['attribute_id'], $uk, $x['has_uk'] !== null]; }
echo json_encode($st), "\n"; arsort($miss); foreach (array_slice($miss, 0, 15, true) as $k => $c) echo "  no translation x$c: ", mb_substr($k, 0, 80), "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/attrs_fill_uk_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(array_map(fn($o) => ['product_id' => $o[0], 'attribute_id' => $o[1], 'uk_row_existed' => $o[3]], $ops), JSON_UNESCAPED_UNICODE)) or exit(1);
echo "backup (rows touched; previous UK text was empty or absent): $b\n";
$db->begin_transaction();
$s = $db->prepare("insert into oc_product_attribute (product_id, attribute_id, language_id, text) values (?, ?, 3, ?) on duplicate key update text=if(text='', values(text), text)");
foreach ($ops as [$p, $a, $t]) { $s->bind_param('iis', $p, $a, $t); if (!$s->execute()) { $db->rollback(); exit("failed $p/$a\n"); } }
$db->commit(); echo "written: " . count($ops) . "\n";
