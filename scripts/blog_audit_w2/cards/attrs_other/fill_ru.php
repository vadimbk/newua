<?php
// fill_ru.php <config.php> <backup_dir> <attribute ids file (first column, header line)> <values_ru.tsv> [--apply]
// 2026-12-19, after the 141 group-8 attributes without an RU name got one: their card rows with a UK text and a missing or
// empty RU text get an RU text - the UK text as stored when it has no Cyrillic (numbers, codes), otherwise the dictionary
// translation (TSV uk, ru; translated through AI Studio). Untranslated values are skipped and listed. Text stored via oc().
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';
[$cfg, $bdir, $idf, $dictf] = [$argv[1], $argv[2], $argv[3], $argv[4]];
$apply = in_array('--apply', $argv, true);
$m = db_connect($cfg);
$ids = array_filter(array_map(function ($l) { return (int)explode("\t", $l)[0]; }, array_slice(file($idf, FILE_IGNORE_NEW_LINES), 1)));
$D = array(); foreach (array_slice(file($dictf, FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) >= 2 && $c[1] !== '') $D[$c[0]] = $c[1]; }
$rows = rows($m, "SELECT u.product_id, u.attribute_id, u.text uk, r.text ru FROM oc_product_attribute u
    LEFT JOIN oc_product_attribute r ON r.product_id=u.product_id AND r.attribute_id=u.attribute_id AND r.language_id=2
    WHERE u.language_id=3 AND u.attribute_id IN (" . implode(',', $ids) . ") AND TRIM(u.text)<>'' AND (r.text IS NULL OR TRIM(r.text)='')");
$ops = array(); $skip = array();
foreach ($rows as $x) { $t = oc_plain($x['uk']);
  if (!preg_match('/\p{Cyrillic}/u', $t)) $ops[] = array($x, $x['uk']);
  elseif (isset($D[$t])) $ops[] = array($x, oc($D[$t]));
  else $skip[$t] = ($skip[$t] ?? 0) + 1; }
echo json_encode(array('rows' => count($rows), 'write' => count($ops), 'skipped' => array_sum($skip)), JSON_UNESCAPED_UNICODE), "\n";
foreach ($skip as $t => $n) echo "  untranslated ($n): $t\n";
foreach (array_slice($ops, 0, 8) as $o) echo "  {$o[0]['product_id']}/{$o[0]['attribute_id']}: ", oc_plain($o[0]['uk']), " -> ", oc_plain($o[1]), "\n";
if (!$apply || !$ops) { echo $apply ? "nothing to do\n" : "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/attr_ru_rows_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(array_map(function ($o) { return $o[0]; }, $ops), JSON_UNESCAPED_UNICODE)) or fail("cannot write $b");
echo "backup: $b\n";
q($m, 'START TRANSACTION');
foreach ($ops as $o) q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ({$o[0]['product_id']}, {$o[0]['attribute_id']}, 2, " . e($m, $o[1]) . ") ON DUPLICATE KEY UPDATE text=VALUES(text)");
q($m, 'COMMIT');
echo "written: ", count($ops), "\n";
