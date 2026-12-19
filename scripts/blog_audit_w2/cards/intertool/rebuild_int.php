<?php
// rebuild_int.php <config.php> <params.json> <backup_dir> [--apply] [--only=id,id] [--show=N]
// Intertool cards (upc INT-<vendorCode>): rebuild the attribute table (group 8) from the supplier's bilingual feed.
// RU params -> language 2, UA params -> language 3, paired by position (the feed's own convention); attribute name =
// "<name>, <unit lowercased>" as the 2026-08/11 imports did. Attribute found by its RU+UK name pair (normalised: case,
// spaces, punctuation); missing pairs are created in group 8. Every other group-8 row of the card is removed (2018 rows
// with an empty RU text, later rows with Ukrainian text stored as RU). Cards absent from the feed or with RU/UA param
// lists of different length are skipped and counted. Language 1 rows are left alone.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';  // oc(): the admin's htmlspecialchars(ENT_COMPAT) form
// feed values carry <br>; an admin save would escape it into visible text, so it becomes a separator
// wrong-language texts in the supplier feed (e.g. Russian words in the UA feed): ../attrs_other/text_fix.tsv (lang, old, new)
function text_fix($l, $s) { static $M = null;
  if ($M === null) { $M = []; foreach (array_slice(file(__DIR__ . '/../attrs_other/text_fix.tsv', FILE_IGNORE_NEW_LINES), 1) as $x) { $c = explode("\t", $x); if (count($c) === 3) $M[(int)$c[0]][$c[1]] = $c[2]; } }
  return $M[$l][$s] ?? $s; }
function clean_val($s) { $s = html_entity_decode($s, ENT_QUOTES, 'UTF-8');
  $s = preg_replace('/\s*<br\s*\/?>\s*/i', "\x01", $s);
  $s = preg_replace('/([;,])\x01/u', '$1 ', $s); $s = str_replace("\x01", '; ', $s);
  $s = strip_tags($s); $s = preg_replace('/\s+/u', ' ', $s); return trim($s, " ;,"); }
[$cfg, $pf, $bdir] = [$argv[1], $argv[2], $argv[3]];
$apply = in_array('--apply', $argv, true);
$only = []; $show = 0;
foreach ($argv as $a) { if (strpos($a, '--only=') === 0) $only = array_map('intval', explode(',', substr($a, 7)));
  if (strpos($a, '--show=') === 0) $show = (int)substr($a, 7); }
$db = blog_db($cfg); $F = json_decode(file_get_contents($pf), true);
$dec = fn($s) => html_entity_decode($s, ENT_QUOTES, 'UTF-8');
$key = fn($s) => preg_replace('/[\s,.:;\'"`()\/-]+/u', '', mb_strtolower($dec($s)));
// feed defects (2026-12-19): UA name missing for some params, Latin lookalike letters in RU names, a "price" param
const UA_NAME = ['Тип спирали' => 'Тип спіралі', 'Сила тока' => 'Сила струму', 'Максимальная ширина захвата' => 'Максимальна ширина захоплення'];
const FIX_RU = ['Мaксимальная' => 'Максимальная', 'Цeна' => 'Цена'];
$full = fn($p) => trim($p[0]) . (trim($p[1]) !== '' ? ', ' . mb_strtolower(trim($p[1])) : '');
// existing group-8 attributes by name pair; prefer one whose RU name is not Ukrainian
$A = []; $r = $db->query("select a.attribute_id id, d2.name n2, d3.name n3 from oc_attribute a join oc_attribute_description d2 on d2.attribute_id=a.attribute_id and d2.language_id=2 join oc_attribute_description d3 on d3.attribute_id=a.attribute_id and d3.language_id=3 where a.attribute_group_id=8 order by a.attribute_id");
while ($x = $r->fetch_assoc()) { $k = $key($x['n2']) . '|' . $key($x['n3']); $A[$k][] = (int)$x['id']; }  // all ids per name pair; the card's own wins
$w = $only ? 'product_id in (' . implode(',', $only) . ')' : "upc like 'INT-%'";
$P = []; $r = $db->query("select product_id, upc, status, quantity from oc_product where $w"); while ($x = $r->fetch_assoc()) $P[] = $x;
$st = ['cards' => count($P), 'not_in_feed' => 0, 'len_mismatch' => 0, 'no_params' => 0, 'unchanged' => 0, 'changed' => 0, 'changed_in_stock' => 0,
       'rows_deleted' => 0, 'rows_inserted' => 0];
$newA = []; $plan = []; $shown = 0;
foreach ($P as $p) { $id = (int)$p['product_id']; $vc = substr($p['upc'], 4); $f = $F[$vc] ?? null;
  if (!$f || !isset($f['ru'], $f['ua'])) { $st['not_in_feed']++; continue; }
  if (count($f['ru']) !== count($f['ua'])) { $st['len_mismatch']++; continue; }
  $cur = []; $r = $db->query("select pa.attribute_id, pa.language_id, pa.text from oc_product_attribute pa join oc_attribute a on a.attribute_id=pa.attribute_id where a.attribute_group_id=8 and pa.product_id=$id and pa.language_id in (2,3)");
  while ($x = $r->fetch_assoc()) $cur[(int)$x['attribute_id']][(int)$x['language_id']] = $x['text'];
  $tgt = [];
  foreach ($f['ru'] as $i => $ru) { $ua = $f['ua'][$i];
    if (trim($ru[2]) === '' && trim($ua[2]) === '') continue;
    $ru[0] = strtr(trim($ru[0]), FIX_RU); $ua[0] = trim($ua[0]);
    if ($ua[0] === '' && isset(UA_NAME[$ru[0]])) $ua[0] = UA_NAME[$ru[0]];
    if ($ru[0] === '' || $ua[0] === '' || in_array(mb_strtolower($ru[0]), ['цена', 'ціна'], true)) { $st['params_skipped'] = ($st['params_skipped'] ?? 0) + 1; continue; }
    $n2 = $full($ru); $n3 = $full($ua); $k = $key($n2) . '|' . $key($n3);
    if (!isset($A[$k])) { $newA[$k] = [$n2, $n3]; $aid = 'new:' . $k; } else { $aid = $A[$k][0]; foreach ($A[$k] as $c) if (isset($cur[$c])) { $aid = $c; break; } }
    if (isset($tgt[$aid])) continue;  // the same name twice in one offer: keep the first
    $tgt[$aid] = [2 => text_fix(2, clean_val($ru[2])), 3 => text_fix(3, clean_val($ua[2]))]; }
  if (!$tgt) { $st['no_params']++; continue; }
  $same = count($cur) === count($tgt);
  if ($same) foreach ($tgt as $aid => $v) if (!isset($cur[$aid][2], $cur[$aid][3]) || $dec($cur[$aid][2]) !== $v[2] || $dec($cur[$aid][3]) !== $v[3]) { $same = false; break; }
  if ($same) { $st['unchanged']++; continue; }
  $st['changed']++; if ($p['status'] == 1 && $p['quantity'] > 0) $st['changed_in_stock']++;
  $st['rows_deleted'] += array_sum(array_map('count', $cur)); $st['rows_inserted'] += 2 * count($tgt);
  $plan[$id] = $tgt;
  if ($shown < $show) { $shown++; echo "== $id {$p['upc']}\n";
    foreach ($cur as $aid => $v) { $n = $db->query("select name from oc_attribute_description where attribute_id=$aid and language_id=2")->fetch_assoc()['name'] ?? '?';
      echo "  - $aid [", $dec($n), "] RU: ", mb_substr($dec($v[2] ?? '-'), 0, 50), " | UK: ", mb_substr($dec($v[3] ?? '-'), 0, 50), "\n"; }
    foreach ($tgt as $aid => $v) { $nm = is_int($aid) ? $dec($db->query("select name from oc_attribute_description where attribute_id=$aid and language_id=2")->fetch_assoc()['name']) : $newA[substr($aid, 4)][0] . ' (NEW)';
      echo "  + $aid [$nm] RU: ", mb_substr($v[2], 0, 50), " | UK: ", mb_substr($v[3], 0, 50), "\n"; } } }
$st['new_attributes'] = count($newA);
echo json_encode($st), "\n";
if ($newA) echo "new attribute pairs (first 15): ", implode(' ; ', array_map(fn($x) => "$x[0] / $x[1]", array_slice(array_values($newA), 0, 15))), "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
// ---- apply ----
$ids = array_keys($plan); if (!$ids) exit("nothing to do\n");
$bk = []; foreach (array_chunk($ids, 500) as $ch) { $r = $db->query("select * from oc_product_attribute where product_id in (" . implode(',', $ch) . ")"); while ($x = $r->fetch_assoc()) $bk[] = $x; }
$b = rtrim($bdir, '/') . '/intertool_attrs_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(['rows' => $bk, 'new_attributes' => array_values($newA)], JSON_UNESCAPED_UNICODE)) or exit(1);
echo "backup: $b (", count($bk), " rows)\n";
$db->begin_transaction();
$map = [];
foreach ($newA as $k => [$n2, $n3]) {
  $db->query("insert into oc_attribute (attribute_group_id, sort_order) values (8, 0)"); $aid = $db->insert_id;
  $s = $db->prepare("insert into oc_attribute_description (attribute_id, language_id, name) values (?, ?, ?)");
  foreach ([2 => $n2, 3 => $n3] as $l => $n) { $t = oc($n); $s->bind_param('iis', $aid, $l, $t); $s->execute(); }
  $map['new:' . $k] = $aid; }
$del = $db->prepare("delete pa from oc_product_attribute pa join oc_attribute a on a.attribute_id=pa.attribute_id where a.attribute_group_id=8 and pa.product_id=? and pa.language_id in (2,3)");
$ins = $db->prepare("insert into oc_product_attribute (product_id, attribute_id, language_id, text) values (?, ?, ?, ?) on duplicate key update text=values(text)");
foreach ($plan as $id => $tgt) { $del->bind_param('i', $id); $del->execute();
  foreach ($tgt as $aid => $v) { $a = is_int($aid) ? $aid : $map[$aid];
    foreach ([2, 3] as $l) { $t = oc($v[$l]); $ins->bind_param('iiis', $id, $a, $l, $t); if (!$ins->execute()) { $db->rollback(); exit("insert failed $id/$a/$l\n"); } } } }
$db->commit();
echo "written: ", count($plan), " cards, ", count($map), " new attributes\n";
// attributes left without any product row and with an empty RU or UK name (made from defective feed params) are removed
$r = $db->query("select a.attribute_id id from oc_attribute a join oc_attribute_description d2 on d2.attribute_id=a.attribute_id and d2.language_id=2 join oc_attribute_description d3 on d3.attribute_id=a.attribute_id and d3.language_id=3 where a.attribute_group_id=8 and (d2.name='' or d3.name='' or d2.name like '%Цeна%' or d2.name like '%Мaкс%') and not exists (select 1 from oc_product_attribute pa where pa.attribute_id=a.attribute_id)");
while ($x = $r->fetch_assoc()) { $db->query("delete from oc_attribute_description where attribute_id={$x['id']}"); $db->query("delete from oc_attribute where attribute_id={$x['id']}"); echo "removed unused attribute {$x['id']}\n"; }
