<?php
// kinds.php <config> - non-INT enabled cards: (1) split pairs: on one card attribute X has RU text + empty UK, attribute Y has UK
// text + empty RU, and X/Y share a name (RU or UK name, normalised); (2) rows empty in both languages; (3) one language empty, no partner.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$k = fn($s) => preg_replace('/[\s,.:;()\/-]+/u', '', mb_strtolower(html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8')));
$N = []; $r = $db->query("select attribute_id, language_id, name from oc_attribute_description"); while ($x = $r->fetch_assoc()) $N[$x['attribute_id']][$x['language_id']] = $k($x['name']);
$r = $db->query("select p.product_id, p.upc, p.quantity, pa.attribute_id, pa.language_id, pa.text from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id join oc_attribute a on a.attribute_id=pa.attribute_id where p.status=1 and p.upc not like 'INT-%' and pa.language_id in (2,3)");
$P = []; while ($x = $r->fetch_assoc()) { $P[$x['product_id']]['u'] = $x['upc']; $P[$x['product_id']]['q'] = $x['quantity']; $P[$x['product_id']]['a'][$x['attribute_id']][$x['language_id']] = trim($x['text']); }
$S = []; $add = function ($kind, $pf, $q) use (&$S) { $S[$kind][$pf][0] = ($S[$kind][$pf][0] ?? 0) + 1; if ($q > 0) $S[$kind][$pf][1] = ($S[$kind][$pf][1] ?? 0) + 1; };
foreach ($P as $id => $p) { $pf = preg_match('/^([A-Za-z]+)/', $p['u'], $m) ? $m[1] : '(none)'; $ruOnly = $ukOnly = []; $both = 0;
  foreach ($p['a'] as $a => $v) { $ru = $v[2] ?? ''; $uk = $v[3] ?? '';
    if ($ru === '' && $uk === '') $both++; elseif ($uk === '') $ruOnly[] = $a; elseif ($ru === '') $ukOnly[] = $a; }
  $pairs = 0; foreach ($ruOnly as $x) foreach ($ukOnly as $y) if (array_intersect(array_filter([$N[$x][2] ?? '', $N[$x][3] ?? '']), array_filter([$N[$y][2] ?? '', $N[$y][3] ?? '']))) { $pairs++; break; }
  if ($pairs) $add('split_pair', $pf, $p['q']);
  if ($both) $add('both_empty', $pf, $p['q']);
  if (count($ruOnly) + count($ukOnly) > 2 * $pairs) $add('one_lang_unpaired', $pf, $p['q']); }
foreach ($S as $kind => $v) { arsort($v); echo "$kind: ", implode('  ', array_map(fn($pf, $c) => "$pf " . $c[0] . '/' . ($c[1] ?? 0), array_keys($v), $v)), "\n"; }
