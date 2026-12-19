<?php
// Builds final_<kind>.tsv (old, new, ru) from changes_<kind>.tsv after the review: review.tsv holds
// kind TAB id TAB action TAB text, action = reject (drop the AI Studio fix), set (use text instead) or global
// (a pure language fix, applied whatever the RU pair says).
// ru = the RU text the fix was judged against; apply scripts change a row only when its RU pair equals it.
// Usage: php build_final.php <td|attr>
$kind = $argv[1]; $rev = [];
if (is_file('review.tsv')) foreach (file('review.tsv', FILE_IGNORE_NEW_LINES) as $l) { $c = explode("\t", $l); if (($c[0] ?? '') === $kind) $rev[$c[1]] = [$c[2], $c[3] ?? '']; }
$out = ["old\tnew\tru"]; $n = 0; $rj = 0;
foreach (array_slice(file("changes_$kind.tsv", FILE_IGNORE_NEW_LINES), 1) as $l) {
  [$id, $f, $uk, $new, $ru] = array_pad(explode("\t", $l), 5, '');
  if (isset($rev[$id])) { if ($rev[$id][0] === 'reject') { $rj++; continue; }
    if ($rev[$id][0] === 'global') $ru = ''; else $new = $rev[$id][1]; }
  if ($new === $uk) continue;
  $out[] = "$uk\t$new\t$ru"; $n++;
}
file_put_contents("final_$kind.tsv", implode("\n", $out) . "\n"); echo "$kind: final $n, rejected $rj\n";
