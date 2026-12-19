<?php
// Applies reviewed fixes to spec-table cells of UK product descriptions (language 3).
// <fix.tsv>: old_text TAB new_text TAB ru [TAB ops:json]. A cell is changed only when its whole normalized text equals
// old_text and, if ru is not empty, the RU description has the same cell count and the RU cell at that position equals ru. Cells with inner tags are changed only through the 'ops:' phrase list of tag_ops.py (4th column).
// Checks per description: same <td> count, every other cell unchanged. JSON backup before any update; each update
// is guarded by the old value. Usage: php apply_td.php <config.php> <backup_dir> <fix.tsv> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require __DIR__ . '/common.php';
[$cfg, $bdir, $tsv] = [$argv[1], rtrim($argv[2], '/'), $argv[3]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$M = [];
foreach (array_slice(file($tsv, FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) >= 2 && $c[0] !== $c[1]) $M[$c[0]] = [$c[1], $c[3] ?? '', $c[2] ?? '']; }
$r = $db->query("select b.product_id, b.description, a.description from oc_product_description b left join oc_product_description a on a.product_id=b.product_id and a.language_id=2 where b.language_id=3 and (b.description like '%<td%' or b.description like '%&lt;td%')");
$other = 0; $otherT = [];
$upd = []; $cells = 0; $skipped = []; $hit = [];
while ($y = $r->fetch_row()) {
  $html = blog_render($y[1]); $idx = []; $i = -1;
  $ruc = td_list(blog_render((string)$y[2])); if (count($ruc) !== count(td_list($html))) $ruc = null;
  $new = preg_replace_callback(TD_RE, function ($m) use (&$i, &$idx, &$skipped, &$hit, &$other, &$otherT, $M, $y, $ruc) {
    $i++; $t = norm($m[2]); if (!isset($M[$t])) return $m[0];
    [$nt, $nh, $ru] = $M[$t];
    if ($ru !== '' && ($ruc === null || $ruc[$i][0] !== $ru)) { $other++; $otherT[$t] = ($otherT[$t] ?? 0) + 1; return $m[0]; }
    [$a, $mid, $b, $plain] = td_split($m[2]);
    if ($plain) $inner = $a . htmlspecialchars($nt, ENT_NOQUOTES, 'UTF-8') . $b;
    elseif (strpos($nh, 'ops:') === 0) {
      // phrase replacements inside the cell HTML (tag_ops.py); the HTML must hold the phrase as often as the old text
      // text parts with entities decoded (only & < > kept escaped), so phrases match whatever entity style is stored
      $inner = preg_replace_callback('/(<[^>]*>)|([^<]+)/u', fn($x) => $x[1] !== '' ? $x[1] : htmlspecialchars(html_entity_decode($x[2], ENT_QUOTES | ENT_HTML5, 'UTF-8'), ENT_NOQUOTES, 'UTF-8'), $m[2]);
      foreach (json_decode(substr($nh, 4), true) as [$o, $n, $k]) {
        // whole-word match only: the phrase must not continue a letter or digit on either side
        $re = '/(?<![\p{L}\p{N}])' . preg_quote(htmlspecialchars($o, ENT_NOQUOTES, 'UTF-8'), '/') . '(?![\p{L}\p{N}])/u';
        if ($o === '' || preg_match_all($re, $inner) !== $k) { $skipped[] = "$y[0]: $t"; return $m[0]; }
        $nh2 = htmlspecialchars($n, ENT_NOQUOTES, 'UTF-8');
        $inner = preg_replace_callback($re, fn($x) => $nh2, $inner);
      }
    } else { $skipped[] = "$y[0]: $t"; return $m[0]; }
    if (norm($inner) !== $nt) { if ($plain) { fwrite(STDERR, "$y[0]: new cell text check failed for '$t'\n"); exit(1); } $skipped[] = "$y[0] (check): $t"; return $m[0]; }
    $idx[$i] = $nt; $hit[$t] = ($hit[$t] ?? 0) + 1; return $m[1] . $inner . $m[3];
  }, $html);
  if (!$idx) continue;
  $before = td_list($html); $after = td_list($new);
  if (count($before) !== count($after)) { fwrite(STDERR, "$y[0]: td count changed\n"); exit(1); }
  foreach ($after as $k => [$t]) if (($idx[$k] ?? $before[$k][0]) !== $t) { fwrite(STDERR, "$y[0]: cell $k check failed\n"); exit(1); }
  $cells += count($idx); $upd[] = [(int)$y[0], $y[1], blog_store($new)];
}
echo "fixes " . count($M) . ", used " . count($hit) . ", descriptions " . count($upd) . ", cells $cells, skipped (inner tags, no html) " . count($skipped) . ", skipped (other RU) $other\n";
foreach ($skipped as $s) echo "  skip $s\n";
foreach ($otherT as $t => $k) echo "  other RU x$k: $t\n";
foreach (array_diff_key($M, $hit) as $o => $_) echo "  unused: $o\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$stamp = date('Ymd_His');
$bf = "$bdir/uk_td_mt_before_$stamp.json";
if (file_put_contents($bf, json_encode(array_map(fn($u) => ['product_id' => $u[0], 'language_id' => 3, 'description' => $u[1]], $upd), JSON_UNESCAPED_UNICODE)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bf\n";
$s = $db->prepare("update oc_product_description set description=? where product_id=? and language_id=3 and description=?");
$done = 0;
foreach ($upd as [$id, $old, $new]) { $s->bind_param('sis', $new, $id, $old); $s->execute(); if ($s->affected_rows !== 1) { fwrite(STDERR, "product $id affected {$s->affected_rows} after $done\n"); exit(1); } $done++; }
file_put_contents("$bdir/uk_td_mt_products_$stamp.txt", implode("\n", array_column($upd, 0)) . "\n");
echo "written: $done descriptions\n";
