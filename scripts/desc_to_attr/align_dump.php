<?php
// Read-only: decoded RU/UK descriptions of given cards for the RU/UK alignment step. Usage: align_dump.php <config> <ids csv> > cards.json
require __DIR__ . '/desc_to_attr.php';
$m = db_connect($argv[1], true); $out = array();
foreach (explode(',', trim($argv[2])) as $pid) {
    $pid = (int)$pid; $sn = snap($m, $pid); $c = array('md5' => $sn['md5']);
    foreach (array(2 => 'ru', 3 => 'uk') as $l => $k) {
        list($f, $h) = desc_open($sn['desc'][$l]);
        if ($f === null) fail("$pid lang $l: $h");
        $c[$k] = $h; $c["form_$k"] = $f;
        $c["name_$k"] = html_entity_decode(rows($m, "SELECT name FROM oc_product_description WHERE product_id=$pid AND language_id=$l")[0]['name'], ENT_QUOTES, 'UTF-8');
    }
    $out[$pid] = $c;
}
echo json_encode($out, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
