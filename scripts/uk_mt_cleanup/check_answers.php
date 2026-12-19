<?php
// Parses AI Studio answers aistudio/<kind>_pNN.txt.out.txt against the prompts, checks every id is answered once,
// rejects a whole answer file with any missing or extra id (a foreign or partial answer), and writes changes_<kind>.tsv (id, flags, uk, new, ru) for the line-by-line review. Flags: NUM (digit groups
// differ), LAT (Latin tokens differ), LEN (length ratio outside 0.5-2), RUL (new text has ы/э/ъ/ё), SAME (new == uk).
// Usage: php check_answers.php <td|attr>
$kind = $argv[1]; $ch = []; $miss = 0; $files = 0;
foreach (glob("aistudio/{$kind}_p*.txt") as $p) {
  if (substr($p, -8) === '.out.txt') continue;
  $in = []; foreach (file($p, FILE_IGNORE_NEW_LINES) as $l) if (preg_match('/^(\d+)\t(.*)$/u', $l, $m)) { $c = explode("\t", $m[2]); $in[$m[1]] = [$c[0], $c[1] ?? '']; }
  if (!is_file("$p.out.txt")) { echo "$p: no answer\n"; $miss += count($in); continue; }
  $files++; $ans = [];
  foreach (file("$p.out.txt", FILE_IGNORE_NEW_LINES) as $l) if (preg_match('/^(\d+)\t(.*)$/u', $l, $m)) { if (isset($ans[$m[1]])) echo "$p: id {$m[1]} twice\n"; $ans[$m[1]] = trim($m[2]); }
  $lost = array_diff_key($in, $ans); $extra = array_diff_key($ans, $in);
  if ($lost || $extra) { echo "$p: missing " . count($lost) . ", extra " . count($extra) . " - whole file rejected\n"; $miss += count($in); $files--; continue; }
  foreach ($ans as $id => $a) {
    if (!isset($in[$id]) || $a === '=' || $a === '') continue;
    [$uk, $ru] = $in[$id]; $f = [];
    $g = fn($re, $s) => preg_match_all($re, $s, $m) ? implode(' ', $m[0]) : '';
    if ($g('/\d+/', $uk) !== $g('/\d+/', $a)) $f[] = 'NUM';
    if ($g('/[A-Za-z]+/', $uk) !== $g('/[A-Za-z]+/', $a)) $f[] = 'LAT';
    $r = mb_strlen($a) / max(1, mb_strlen($uk)); if ($r < 0.5 || $r > 2) $f[] = 'LEN';
    if (preg_match('/[ыэъё]/iu', $a)) $f[] = 'RUL';
    if ($a === $uk) $f[] = 'SAME';
    $ch[] = "$id\t" . implode(',', $f) . "\t$uk\t$a\t$ru";
  }
}
file_put_contents("changes_$kind.tsv", "id\tflags\tuk\tnew\tru\n" . implode("\n", $ch) . "\n");
echo "$kind: files answered $files, missing ids $miss, changes " . count($ch) . "\n";
