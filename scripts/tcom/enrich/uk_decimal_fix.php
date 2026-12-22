<?php
/**
 * uk_decimal_fix.php --config=<config.php> [--apply]: UK attribute values of EMT cards with "0, 75" where the RU value of the same
 * attribute has "0,75" (machine translation put a space after the decimal comma). Journal before_uk_decimal_<time>.json in --save dir.
 */
$o = array('save' => 'save/tcom_enrich_20261222/spec2'); foreach (array_slice($argv, 1) as $a) if (preg_match('/^--([a-z-]+)(?:=(.*))?$/', $a, $m)) $o[$m[1]] = isset($m[2]) ? $m[2] : true;
require $o['config']; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$q = $m->query("SELECT u.product_id, u.attribute_id, u.text ut, r.text rt FROM oc_product_attribute u JOIN oc_product_attribute r ON r.product_id = u.product_id AND r.attribute_id = u.attribute_id AND r.language_id = 2
    JOIN oc_product p ON p.product_id = u.product_id WHERE u.language_id = 3 AND p.upc LIKE '%EMT-%' AND u.text REGEXP '[0-9], [0-9]'");
$fix = array();
while ($r = $q->fetch_assoc()) {
    $ru = html_entity_decode($r['rt'], ENT_QUOTES, 'UTF-8'); $uk = html_entity_decode($r['ut'], ENT_QUOTES, 'UTF-8');
    $new = preg_replace_callback('/(\d+), (\d+)/u', function ($x) use ($ru) { return (strpos($ru, "$x[1],$x[2]") !== false && strpos($ru, "$x[1], $x[2]") === false) ? "$x[1],$x[2]" : $x[0]; }, $uk);
    if ($new !== $uk) $fix[] = array('pid' => (int)$r['product_id'], 'aid' => (int)$r['attribute_id'], 'before' => $r['ut'], 'after' => htmlspecialchars($new, ENT_COMPAT, 'UTF-8', false), 'ru' => $ru, 'uk' => $uk, 'new' => $new);
}
echo count($fix), " values\n"; foreach (array_slice($fix, 0, 12) as $f) echo "  $f[pid] | $f[ru] | $f[uk] -> $f[new]\n";
if (!empty($o['apply']) && $fix) {
    file_put_contents($o['save'] . '/before_uk_decimal_' . date('Ymd_His') . '.json', json_encode($fix, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
    $m->begin_transaction(); $n = 0;
    foreach ($fix as $f) { $m->query("UPDATE oc_product_attribute SET text = '" . $m->real_escape_string($f['after']) . "' WHERE product_id = $f[pid] AND attribute_id = $f[aid] AND language_id = 3"); $n += $m->affected_rows; }
    $m->commit(); echo "updated $n\n";
}
