<?php
// fix_baku.php <config.php> <backup_dir> [--apply] - BAKU BK-878L 3369 / BK-878L2 3370 cards, 2026-12-19.
// No BAKU manual exists online; facts from the device itself (AliExpress gallery photos, a296/dl/ali/z2.jpg, z3.jpg):
// BK-878L2 front panel: SOLDERING knob 200-480, SMD REWORK knob 100-450, AIR knob 1-8, dual LED display;
// BK-878L: hot air set by up/down buttons with a TEMP display, iron by a knob with a HEATER LED; replacement BAKU handle for 878L
// (a296/dl/ali2) = fan in the handle. Removed: "auto-off at 100 C" (no source), "thermocouple prevents voltage on parts".
// 3369 "iron 100-450" was the hot-air range (resellers + 878L2 panel) -> relabelled as hot air. UK paragraphs via AI Studio.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]]; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $e = fn($s) => htmlspecialchars(str_replace("'", '&#39;', $s), ENT_COMPAT, 'UTF-8');
$P = []; foreach (array_slice(file(__DIR__ . '/ru.tsv', FILE_IGNORE_NEW_LINES), 0) as $l) { [$k, $v] = explode("\t", $l, 2); $P[2][$k] = $v; }
$o = file_get_contents(__DIR__ . '/uk_in.txt.out.txt'); preg_match_all('/^(\d)\t(.*)$/m', $o, $m, PREG_SET_ORDER); foreach ($m as $x) $P[3][$x[1]] = $x[2];
$rows = []; foreach ([3369, 3370] as $id) foreach ([2, 3] as $l) $rows["$id|$l"] = $db->query("select * from oc_product_description where product_id=$id and language_id=$l")->fetch_assoc();
$bk = $rows; $n = 0;
$rep = function ($id, $l, $old, $new) use (&$rows, &$n) { $s = $rows["$id|$l"]['description'];
  // descriptions use CRLF: prefer the CRLF form of multi-line fragments
  if (strpos($old, "\n") !== false && substr_count($s, str_replace("\n", "\r\n", $old)) === 1) { $old = str_replace("\n", "\r\n", $old); $new = str_replace("\n", "\r\n", $new); }
  elseif (strpos($old, "\n") !== false && $new !== '' && strpos($s, str_replace("\n", "\r\n", $new)) !== false) { $old = str_replace("\n", "\r\n", $old); $new = str_replace("\n", "\r\n", $new); }
  if ($new === '' && strpos($s, $old) === false) { echo "$id/$l already removed\n"; return; }
  if ($new !== '' && strpos($s, $new) !== false && strpos($s, $old) === false) { echo "$id/$l already\n"; return; }
  $c = substr_count($s, $old); if ($c !== 1) exit("$id/$l: count $c for " . substr($old, 0, 120) . "\n");
  $rows["$id|$l"]['description'] = str_replace($old, $new, $s); $n++; echo "$id/$l ok\n"; };
foreach ([[3369, '1'], [3370, '2']] as [$id, $k]) foreach ([2, 3] as $l) {
  $dec = htmlspecialchars_decode($rows["$id|$l"]['description'], ENT_COMPAT);
  $new = '<p>' . $P[$l][$k] . '</p>';
  if (strpos($rows["$id|$l"]['description'], $e($new)) !== false) { echo "$id/$l p already\n"; continue; }
  if (!preg_match('~<p>(<strong>Паяльн[^<]*BAKU[^<]*</strong>.*?)</p>~s', $dec, $mm)) exit("$id/$l: no first p\n");
  $rep($id, $l, $e('<p>' . $mm[1] . '</p>'), $e($new)); }
$rep(3369, 2, $e("\n\t<li>Автовыключение станции при опускании температуры до 100&deg;С</li>"), '');
$rep(3370, 2, $e("\n\t<li>Автовыключение станции при опускании температуры до 100&deg;С</li>"), '');
$rep(3369, 3, $e("\n\t<li>Автовимкнення станції при опусканні температури до 100 &deg; С</li>"), '');
$rep(3370, 3, $e("\n\t<li>Автовимкнення станції при опусканні температури до 100 &deg; С</li>"), '');
$rep(3369, 2, $e("<td>Температурный диапазон паяльника</td>\n\t\t\t<td>100-450&deg;С</td>"), $e("<td>Температурный диапазон термофена</td>\n\t\t\t<td>100-450&deg;С</td>"));
$rep(3369, 3, $e("<td>Температурний діапазон паяльника</td>\n\t\t\t<td>100-450 &deg; С</td>"), $e("<td>Температурний діапазон термофена</td>\n\t\t\t<td>100-450 &deg; С</td>"));
$rep(3370, 2, $e("<td>Температурный диапазон паяльника</td>\n\t\t\t<td>100-450&deg;С</td>\n\t\t</tr>"), $e("<td>Температурный диапазон паяльника</td>\n\t\t\t<td>200-480&deg;С</td>\n\t\t</tr>\n\t\t<tr>\n\t\t\t<td>Температурный диапазон термофена</td>\n\t\t\t<td>100-450&deg;С</td>\n\t\t</tr>"));
$rep(3370, 3, $e("<td>Температурний діапазон паяльника</td>\n\t\t\t<td>100-450 &deg; С</td>\n\t\t</tr>"), $e("<td>Температурний діапазон паяльника</td>\n\t\t\t<td>200-480 &deg; С</td>\n\t\t</tr>\n\t\t<tr>\n\t\t\t<td>Температурний діапазон термофена</td>\n\t\t\t<td>100-450 &deg; С</td>\n\t\t</tr>"));
// attributes: 108 iron range, 111 hot-air range
$A = [[3369, 108, null], [3369, 111, '100-450°С'], [3370, 108, '200-480°С'], [3370, 111, '100-450°С']]; $aops = [];
foreach ($A as [$id, $a, $t]) foreach ([2, 3] as $l) { $cur = $db->query("select text from oc_product_attribute where product_id=$id and attribute_id=$a and language_id=$l")->fetch_row();
  $cur = $cur ? $cur[0] : null; if ($cur !== $t) { $aops[] = [$id, $a, $l, $t]; echo "attr $id/$a/$l: ", var_export($cur, true), " -> ", var_export($t, true), "\n"; } }
echo "$n text changes, ", count($aops), " attribute changes\n";
if (!$apply || (!$n && !$aops)) { echo $apply ? "nothing\n" : "dry-run\n"; exit(0); }
$ab = $db->query("select * from oc_product_attribute where product_id in (3369,3370)")->fetch_all(MYSQLI_ASSOC);
$b = rtrim($bdir, '/') . '/baku_cards_before_' . date('Ymd_His') . '.json'; file_put_contents($b, json_encode(['desc' => $bk, 'attr' => $ab], JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$st = $db->prepare("update oc_product_description set description=? where product_id=? and language_id=?");
foreach ($rows as $k => $r) { [$id, $l] = array_map('intval', explode('|', $k)); $st->bind_param('sii', $r['description'], $id, $l); $st->execute(); }
$del = $db->prepare("delete from oc_product_attribute where product_id=? and attribute_id=? and language_id=?");
$ins = $db->prepare("insert into oc_product_attribute (product_id, attribute_id, language_id, text) values (?,?,?,?) on duplicate key update text=values(text)");
foreach ($aops as [$id, $a, $l, $t]) { if ($t === null) { $del->bind_param('iii', $id, $a, $l); $del->execute(); } else { $ins->bind_param('iiis', $id, $a, $l, $t); $ins->execute(); } }
echo "written\n";
$root = dirname(dirname($cfg)); $sf = "$root/storage/lscache_autopurge_state.json"; $lk = "$root/storage/lscache_autopurge.lock";
if (is_file($sf)) { $h = fopen($lk, 'c'); flock($h, LOCK_EX); $j = json_decode(file_get_contents($sf), true);
  if (is_array($j)) { foreach ([3369, 3370] as $id) if (isset($j[$id])) $j[$id] = 'invalidated'; file_put_contents($sf, json_encode($j)); echo "autopurge state invalidated\n"; }
  flock($h, LOCK_UN); fclose($h); } else echo "no autopurge state\n";
