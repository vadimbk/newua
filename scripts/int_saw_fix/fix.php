<?php
/**
 * Three INTERTOOL chain saws (DT-2204, DT-2205, WT-0624, no longer in the feed) held marketplace filter buckets instead of their own
 * values ("Мощность двигателя 2001 - 3000", "Вес 7 - 8.9", "Длина шины 400 - 500"). Values from their names and texts; buckets without
 * a source are dropped. lsphp74. fix --config=<cfg> --journal=<f> [--dry-run] | rollback --config=<cfg> --journal=<f>
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
$OPS = array(   // pid => [[RU name, UK name, RU value, UK value | null = delete]]
 117895 => array(array('Длина шины, мм', 'Довжина шини, мм', '405', '405'), array('Мощность двигателя, Вт', null, '2400', '2400'),
                 array('Скорость цепи на холостом ходу, об/мин', null, null, null), array('Скорость цепи на холостом ходу, м/мин', null, '800', '800')),
 127742 => array(array('Длина шины, мм', null, '405', '405'), array('Мощность двигателя, Вт', null, '2400', '2400'), array('Вес, кг', null, null, null)),
 128569 => array(array('Длина шины, мм', null, '405', '405'), array('Мощность двигателя, Вт', null, '2600', '2600'), array('Вес, кг', null, null, null),
                 array('Шина, мм', null, null, null), array('Скорость цепи на холостом ходу, м/мин', null, '840', '840')),
);
$aid = function ($ru) use ($m) {   // the attribute of this RU name used most on the site
    $r = rows($m, "SELECT d.attribute_id FROM oc_attribute_description d LEFT JOIN oc_product_attribute pa ON pa.attribute_id=d.attribute_id WHERE d.language_id=2 AND d.name=" . e($m, $ru) . " GROUP BY d.attribute_id ORDER BY COUNT(pa.product_id) DESC LIMIT 1");
    if (!$r) fail("no attribute $ru"); return (int)$r[0]['attribute_id'];
};
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); q($m, 'START TRANSACTION');
    foreach ($J as $pid => $rows) { q($m, 'DELETE FROM oc_product_attribute WHERE product_id=' . (int)$pid); foreach ($rows as $a) q($m, 'INSERT INTO oc_product_attribute SET product_id=' . (int)$pid . ', attribute_id=' . (int)$a['attribute_id'] . ', language_id=' . (int)$a['language_id'] . ', text=' . e($m, $a['text'])); }
    q($m, 'COMMIT'); say('rolled back ' . count($J)); exit;
}
q($m, 'START TRANSACTION'); $J = array();
foreach ($OPS as $pid => $ops) {
    $J[$pid] = rows($m, "SELECT attribute_id, language_id, text FROM oc_product_attribute WHERE product_id=$pid ORDER BY attribute_id, language_id");
    foreach ($ops as $op) {
        $id = $aid($op[0]);
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$id");
        if ($op[2] !== null) { q($m, "INSERT INTO oc_product_attribute SET product_id=$pid, attribute_id=$id, language_id=2, text=" . e($m, $op[2])); q($m, "INSERT INTO oc_product_attribute SET product_id=$pid, attribute_id=$id, language_id=3, text=" . e($m, $op[3])); }
        say("$pid: $op[0] " . ($op[2] === null ? 'deleted' : "= $op[2]"));
    }
}
file_put_contents(need($o, 'journal'), json_encode($J, JSON_UNESCAPED_UNICODE));
if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run, rolled back'); } else { q($m, 'COMMIT'); say('written, journal ' . $o['journal']); }
