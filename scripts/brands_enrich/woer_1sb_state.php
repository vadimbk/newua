<?php
// Current size and colour of the W-1SB cards for woer_1sb.py: lsphp74 woer_1sb_state.php <ids comma list> > cards.json
$s = file_get_contents('/var/www/ls.radio-shop.com.ua/html/config.php');
preg_match_all("/define\('(DB_\w+)',\s*'([^']*)'/", $s, $mm);
$d = array_combine($mm[1], $mm[2]);
$m = new mysqli($d['DB_HOSTNAME'], $d['DB_USERNAME'], $d['DB_PASSWORD'], $d['DB_DATABASE']);
$m->set_charset('utf8mb4');
$ids = implode(',', array_map('intval', explode(',', $argv[1])));
$map = [4756 => 'd0', 4757 => 'd1', 2645 => 'col'];
$out = [];
foreach ($m->query("SELECT product_id, attribute_id, language_id, text FROM oc_product_attribute WHERE product_id IN ($ids) AND attribute_id IN (4756,4757,2645)") as $r) {
    $k = $map[$r['attribute_id']];
    if ($k === 'col') $k .= $r['language_id'] == 2 ? '_ru' : '_uk';
    elseif ($r['language_id'] != 2) continue;
    $out[$r['product_id']][$k] = $r['text'];
}
echo json_encode($out, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), "\n";
foreach ($m->query("SELECT r.attribute_id, r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2 AND r.attribute_id IN (4756,4757)") as $r) fwrite(STDERR, json_encode($r, JSON_UNESCAPED_UNICODE) . "\n");
