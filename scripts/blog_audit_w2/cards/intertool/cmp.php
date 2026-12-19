<?php
// cmp.php <config> <params.json> [id..] - Intertool cards: DB attributes vs feed params, matched by name ("Name" or "Name, unit").
// Without ids: all products with upc INT-%, summary only.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $F = json_decode(file_get_contents($argv[2]), true); $ids = array_map('intval', array_slice($argv, 3));
$d = fn($s) => html_entity_decode($s, ENT_QUOTES, 'UTF-8');
$norm = fn($s) => mb_strtolower(trim(preg_replace('/\s+/u', ' ', $s)));
$q = $ids ? "product_id in (" . implode(',', $ids) . ")" : "upc like 'INT-%'";
$r = $db->query("select product_id, upc, status, quantity from oc_product where $q");
$stat = []; 
while ($p = $r->fetch_assoc()) { $vc = substr($p['upc'], 4); $f = $F[$vc] ?? null;
  $attrs = []; $ar = $db->query("select pa.attribute_id a, pa.language_id l, pa.text, ad.name from oc_product_attribute pa join oc_attribute_description ad on ad.attribute_id=pa.attribute_id and ad.language_id=pa.language_id where pa.product_id={$p['product_id']} and pa.language_id in (2,3)");
  while ($x = $ar->fetch_assoc()) $attrs[$x['a']][$x['l']] = [$d($x['name']), $d($x['text'])];
  if ($ids) echo "== {$p['product_id']} {$p['upc']} q={$p['quantity']}", $f ? '' : ' NOT IN FEED', "\n";
  if (!$f) { $stat['not_in_feed'] = ($stat['not_in_feed'] ?? 0) + 1; continue; }
  foreach ($attrs as $a => $v) {
    $prob = [];
    foreach ([2 => 'ru', 3 => 'ua'] as $l => $fl) {
      $nm = $v[$l][0] ?? ''; $tx = $v[$l][1] ?? ''; $hit = null;
      foreach ($f[$fl] ?? [] as $pp) { $full = $pp[1] !== '' ? $pp[0] . ', ' . $pp[1] : $pp[0];
        if ($norm($full) === $norm($nm) || $norm($pp[0]) === $norm($nm)) { $hit = $pp[2]; break; } }
      if ($hit === null) { $prob[] = "$fl:name-not-in-feed"; continue; }
      if (trim($tx) === '' && trim($hit) !== '') $prob[] = "$fl:empty";
      elseif ($norm($tx) !== $norm($d($hit))) $prob[] = "$fl:differs";
      if ($ids) $v[$l][2] = $hit; }
    foreach ($prob as $pr) $stat[$pr] = ($stat[$pr] ?? 0) + 1;
    if ($prob) $stat['products'][$p['product_id']] = 1;
    if ($ids && $prob) { echo "  $a ", implode(' ', $prob), "\n";
      foreach ([2, 3] as $l) echo "    $l db: ", mb_substr($v[$l][1] ?? '-', 0, 150), "\n    $l fd: ", mb_substr($v[$l][2] ?? '-', 0, 150), "\n"; } } }
$np = count($stat['products'] ?? []); unset($stat['products']); echo json_encode($stat), " products with any problem: $np\n";
