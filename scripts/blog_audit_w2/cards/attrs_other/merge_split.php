<?php
// merge_split.php <config.php> <backup_dir> [--apply] [--show=N] [--upc=BOC-%]
// Non-Intertool cards, 2026-12-19.
// (A) split pairs: on one card attribute X has RU text and no/empty UK, attribute Y has UK text and no/empty RU, and X and Y
//     share a name (RU or UK name, normalised). Both halves go to one attribute (the one with a proper RU and UK name), the
//     other attribute's rows of that card are deleted. Only unambiguous pairs (one partner each way).
// (B) rows of an attribute that are empty in every language of the card (blank value on the page) are deleted.
// Text is moved as stored (no re-encoding). Backup: every attribute row of the touched cards.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true); $show = 0; $upc = '';
foreach ($argv as $a) { if (strpos($a, '--show=') === 0) $show = (int)substr($a, 7); if (strpos($a, '--upc=') === 0) $upc = substr($a, 6); }
$db = blog_db($cfg);
// pairs whose names do not match automatically (one half has no RU name): HOEGERT fabric density, visibility class
const FORCE = [[4431, 3619], [4432, 3620]];
$dec = fn($s) => html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
$k = fn($s) => preg_replace('/[\s,.:;()\/-]+/u', '', mb_strtolower($dec($s)));
$N = []; $r = $db->query("select attribute_id, language_id, name from oc_attribute_description where language_id in (2,3)");
while ($x = $r->fetch_assoc()) $N[(int)$x['attribute_id']][(int)$x['language_id']] = $dec($x['name']);
$good = function ($a) use ($N) { $n2 = $N[$a][2] ?? ''; $n3 = $N[$a][3] ?? '';
  $uk_ok = $n3 !== '' && ($n3 !== $n2 || preg_match("/[іїєґІЇЄҐ']/u", $n3)) && !preg_match('/[ыэъё]/u', $n3);
  return ($n2 !== '' && !preg_match("/[іїєґІЇЄҐ]/u", $n2) ? 2 : 0) + ($uk_ok ? 1 : 0); };
$w = "p.upc not like 'INT-%'" . ($upc !== '' ? " and p.upc like '" . $db->real_escape_string($upc) . "'" : '');
$r = $db->query("select p.product_id, p.quantity, p.status, pa.attribute_id, pa.language_id, pa.text from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id join oc_attribute a on a.attribute_id=pa.attribute_id where $w and pa.language_id in (2,3)");
$P = []; while ($x = $r->fetch_assoc()) { $P[(int)$x['product_id']]['q'] = $x['status'] == 1 && $x['quantity'] > 0; $P[(int)$x['product_id']]['a'][(int)$x['attribute_id']][(int)$x['language_id']] = $x['text']; }
$ops = []; $st = ['pairs' => 0, 'pair_cards' => 0, 'pair_cards_in_stock' => 0, 'ambiguous' => 0, 'empty_rows_attrs' => 0, 'empty_cards' => 0]; $shown = 0;
foreach ($P as $id => $p) { $ru = $uk = []; $emp = [];
  foreach ($p['a'] as $a => $v) { $t2 = trim($dec($v[2] ?? '')); $t3 = trim($dec($v[3] ?? ''));
    if ($t2 === '' && $t3 === '') $emp[] = $a; elseif ($t3 === '') $ru[] = $a; elseif ($t2 === '') $uk[] = $a; }
  $names = fn($a) => array_values(array_filter([$k($N[$a][2] ?? ''), $k($N[$a][3] ?? '')]));
  $cand = []; foreach ($ru as $x) foreach ($uk as $y) if (array_intersect($names($x), $names($y)) || in_array([$x, $y], FORCE, true) || in_array([$y, $x], FORCE, true)) $cand[] = [$x, $y];
  $cx = array_count_values(array_column($cand, 0)); $cy = array_count_values(array_column($cand, 1)); $np = 0;
  foreach ($cand as [$x, $y]) { if ($cx[$x] > 1 || $cy[$y] > 1) { $st['ambiguous']++; continue; }
    $t = $good($y) > $good($x) ? $y : $x; $o = $t === $x ? $y : $x;
    $ops[] = ['pair', $id, $t, $o, $p['a'][$x][2], $p['a'][$y][3]]; $np++;
    if ($shown < $show) { $shown++; echo "$id: keep $t [{$N[$t][2]} / " . ($N[$t][3] ?? '') . "] drop $o [" . ($N[$o][2] ?? '') . " / " . ($N[$o][3] ?? '') . "] RU '" . mb_substr($dec($p['a'][$x][2]), 0, 40) . "' UK '" . mb_substr($dec($p['a'][$y][3]), 0, 40) . "'\n"; } }
  if ($np) { $st['pairs'] += $np; $st['pair_cards']++; if ($p['q']) $st['pair_cards_in_stock']++; }
  if ($emp) { $st['empty_rows_attrs'] += count($emp); $st['empty_cards']++; foreach ($emp as $a) $ops[] = ['empty', $id, $a]; } }
echo json_encode($st), "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$ids = array_values(array_unique(array_column($ops, 1))); if (!$ids) exit("nothing to do\n");
$bk = []; foreach (array_chunk($ids, 500) as $ch) { $r = $db->query("select * from oc_product_attribute where product_id in (" . implode(',', $ch) . ")"); while ($x = $r->fetch_assoc()) $bk[] = $x; }
$b = rtrim($bdir, '/') . '/attrs_merge_split_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b (" . count($bk) . " rows)\n";
$db->begin_transaction();
$del = $db->prepare("delete from oc_product_attribute where product_id=? and attribute_id=? and language_id in (2,3)");
$up = $db->prepare("insert into oc_product_attribute (product_id, attribute_id, language_id, text) values (?, ?, ?, ?) on duplicate key update text=values(text)");
foreach ($ops as $o) {
  if ($o[0] === 'empty') { $del->bind_param('ii', $o[1], $o[2]); $del->execute(); continue; }
  [, $id, $t, $x, $t2, $t3] = $o;
  $del->bind_param('ii', $id, $x); $del->execute();
  foreach ([2 => $t2, 3 => $t3] as $l => $txt) { $up->bind_param('iiis', $id, $t, $l, $txt); if (!$up->execute()) { $db->rollback(); exit("failed $id/$t/$l\n"); } } }
$db->commit(); echo "written: " . count($ops) . " operations on " . count($ids) . " cards\n";
