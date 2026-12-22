<?php
// Merge a duplicate brand into the main one: products move, the duplicate's rows are deleted (kept in the journal).
// Usage: lsphp74 merge_brand.php <site root> plan|apply|rollback <from_id> <to_id> <journal.json>
[$_, $root, $mode, $from, $to, $jf] = $argv; $from = (int)$from; $to = (int)$to;
require "$root/html/config.php";
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $m->set_charset('utf8mb4');
echo DB_DATABASE, " $mode $from -> $to\n";
$all = function ($q) use ($m) { $r = $m->query($q); $o = []; while ($x = $r->fetch_assoc()) $o[] = $x; return $o; };
if ($mode == 'rollback') {
	$j = json_decode(file_get_contents($jf), true);
	foreach (['oc_manufacturer', 'oc_manufacturer_description', 'oc_manufacturer_to_store'] as $t) foreach ($j[$t] as $row) {
		$m->query("INSERT INTO $t SET " . implode(',', array_map(fn($k, $v) => "`$k`=" . ($v === null ? 'NULL' : "'" . $m->real_escape_string($v) . "'"), array_keys($row), $row)));
	}
	$m->query("UPDATE oc_product SET manufacturer_id=$from WHERE manufacturer_id=$to AND product_id IN (" . implode(',', array_map('intval', $j['products'])) . ")");
	echo "restored, products back: ", $m->affected_rows, "\n"; exit;
}
$j = ['from' => $from, 'to' => $to,
	'oc_manufacturer' => $all("SELECT * FROM oc_manufacturer WHERE manufacturer_id=$from"),
	'oc_manufacturer_description' => $all("SELECT * FROM oc_manufacturer_description WHERE manufacturer_id=$from"),
	'oc_manufacturer_to_store' => $all("SELECT * FROM oc_manufacturer_to_store WHERE manufacturer_id=$from"),
	'products' => array_column($all("SELECT product_id FROM oc_product WHERE manufacturer_id=$from"), 'product_id')];
$main = $all("SELECT name FROM oc_manufacturer WHERE manufacturer_id=$to");
$seo = $all("SELECT COUNT(*) n FROM oc_seo_url WHERE query='manufacturer_id=$from'")[0]['n'];
echo "from: ", json_encode($j['oc_manufacturer'], JSON_UNESCAPED_UNICODE), "\nto: ", json_encode($main, JSON_UNESCAPED_UNICODE), "\nproducts ", count($j['products']), ": ", implode(',', $j['products']), "\nseo rows of from: $seo\n";
if ($mode != 'apply') exit;
if (!$main || !$j['oc_manufacturer'] || $seo) { echo "precondition failed - nothing written\n"; exit(1); }
if (file_exists($jf)) { echo "journal exists - nothing written\n"; exit(1); }
file_put_contents($jf, json_encode($j, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
$m->query("UPDATE oc_product SET manufacturer_id=$to WHERE manufacturer_id=$from"); echo "products moved ", $m->affected_rows, "\n";
foreach (['oc_manufacturer_to_store', 'oc_manufacturer_description', 'oc_manufacturer'] as $t) { $m->query("DELETE FROM $t WHERE manufacturer_id=$from"); echo "$t deleted ", $m->affected_rows, "\n"; }
echo "journal $jf\n";
