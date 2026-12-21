<?php
/** dups_prod_plan.php <prod config.php> <save dir> <feed.json: code -> [[qty, UAH]]>: READ ONLY plan of the duplicate merge for prod -> <save dir>/dups_prod_plan.json. keep <- dup, then the final code.
 *  Stock and price: from the Virok feed (UAH / 45, as the import sets them); a code that is not in the feed keeps the live card's values. Specials go to 90% of the new price. lsphp74 */
require $argv[1]; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT); if (DB_DATABASE !== 'radioshop') exit("prod only\n");
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8'); $m->query('SET SESSION TRANSACTION READ ONLY');
$rows = function ($q) use ($m) { return $m->query($q)->fetch_all(MYSQLI_ASSOC); }; $F = json_decode(file_get_contents($argv[3]), true);
$P = array(array(880031, 436, 'YT-7201'), array(879328, 879329, 'YT-2299'), array(879585, 7789463, 'YT-242081'), array(7789134, 7804495, 'YT-55503'), array(7789171, 7789157, 'YT-82925'), array(7789238, 7809069, 'YT-818171'), array(7789325, 7809070, 'YT-84672'),
    array(7789479, 7809077, 'YT-17629'), array(7789584, 7789512, 'YT-08550'), array(7789892, 7804490, 'YT-85016'), array(7795358, 7809087, 'YT-25671'), array(7789502, 7809074, '06004'), array(7789542, 7809073, '06003'), array(7789643, 7809066, '08900'),
    array(7789790, 7809071, '06012'), array(7790070, 7809068, 'YT-23247'), array(7795729, 7809088, 'YT-46814'), array(877672, 900540, '0-68-012'), array(898329, 900600, 'STHT1-77354'), array(7789538, 7809075, '44V173-1'), array(7809076, 0, '44V140-1'),
    array(879936, 0, 'YT-0467'), array(7789729, 0, 'YT-60403'), array(879608, 0, ''));
$get = function ($id) use ($rows) { return $rows("SELECT p.product_id id,p.upc,p.status,p.quantity q,p.price,(SELECT COUNT(*) FROM oc_order_product WHERE product_id=p.product_id) orders,p.viewed,(SELECT price FROM oc_product_special WHERE product_id=p.product_id LIMIT 1) sp FROM oc_product p WHERE p.product_id=" . (int)$id)[0]; };
$O = array(); $seen = array();
foreach ($P as $p) { $a = $get($p[0]); $b = $p[1] ? $get($p[1]) : null; foreach (array($p[0], $p[1]) as $x) if ($x) { if (isset($seen[$x])) exit("$x twice\n"); $seen[$x] = 1; }
    if ($b && ($b['orders'] > $a['orders'])) echo "CHECK $p[1] has more orders than $p[0]\n"; $code = $p[2]; $f = $code !== '' && isset($F[$code]) ? $F[$code][0] : null; $live = $b && $b['q'] > 0 ? $b : $a;
    $q = $f ? (int)$f[0] : (int)$live['q']; $pr = $f ? round($f[1] / 45, 4) : (float)$live['price']; $upc = $code === '' ? '1V-YT-2370' : 'V-' . $code;
    $o = $rows("SELECT product_id FROM oc_product WHERE upc IN ('" . $m->real_escape_string($upc) . "') AND product_id NOT IN (" . (int)$p[0] . ',' . (int)$p[1] . ')'); if ($o) echo "note $upc is also on " . implode(',', array_column($o, 'product_id')) . "\n";
    $O[] = array('keep' => $p[0], 'dup' => $p[1], 'upc' => $upc, 'quantity' => $q, 'price' => $pr, 'special' => $a['sp'] === null ? null : round($pr * 0.9, 2), 'in_feed' => (bool)$f, 'was' => array($a, $b));
    printf("%s <- %s | %s -> %s | qty %d%s -> %d | price %.2f -> %.2f | %s | orders %d%s\n", $p[0], $p[1] ?: '-', $a['upc'], $upc, $a['q'], $b ? "/$b[q]" : '', $q, $a['price'], $pr, $f ? 'feed' : 'not in feed', $a['orders'], $b ? "/$b[orders]" : ''); }
file_put_contents($argv[2] . '/dups_prod_plan.json', json_encode($O)); echo count($O), " lines\n--- other cards with one code, on and off the import\n";
foreach ($rows("SELECT a.product_id x,b.product_id y,a.upc,a.quantity qa,b.quantity qb,a.status sa,b.status sb FROM oc_product a JOIN oc_product b ON b.upc=CONCAT('1',a.upc) WHERE a.upc LIKE 'V-%'") as $r) if (!isset($seen[$r['x']]) || !isset($seen[$r['y']])) echo json_encode($r), "\n";
foreach ($rows("SELECT upc,GROUP_CONCAT(product_id) g FROM oc_product WHERE upc LIKE 'V-%' OR upc LIKE '1V-%' GROUP BY upc HAVING COUNT(*)>1") as $r) if (array_diff(explode(',', $r['g']), array_keys($seen))) echo 'same code ', json_encode($r), "\n";
