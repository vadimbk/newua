<?php
// Builds AI Studio review prompts from td_cells.tsv / attr_values.tsv: aistudio/<kind>_pNN.txt.
// Skipped: UK == RU and the text holds only numbers, Latin, signs and unit words common to RU and UK.
// Usage: php build_prompts.php <td|attr> <lines per file>
[$kind, $per] = [$argv[1], (int)$argv[2]];
$UNITS = ['кг','г','мг','мм','см','м','км','мкм','нм','т','в','мв','кв','мкв','а','ма','мка','ка','вт','мвт','квт','гц','кгц','мгц','ггц',
  'ом','ком','мом','гом','л','мл','н','нм','бар','па','кпа','мпа','дб','дбм','пф','нф','мкф','ф','мгн','мкгн','гн','мм²','мм2','м²','м2','см²','шт','х','мбит','кбит','гб','мб','кб','тб'];
$src = $kind === 'td' ? 'td_cells.tsv' : 'attr_values.tsv';
$rows = array_map(fn($l) => explode("\t", $l), array_slice(file($src, FILE_IGNORE_NEW_LINES), 1));
$keep = []; $skip = 0;
foreach ($rows as $c) {
  [$id, $uk, $ru, $ctx] = $kind === 'td' ? [$c[0], $c[3], $c[4], ''] : [$c[0], $c[2], $c[3], $c[4]];
  if ($uk === $ru) {
    preg_match_all('/\p{Cyrillic}[\p{Cyrillic}²2]*/u', $uk, $m);
    if (!array_diff(array_map('mb_strtolower', $m[0]), $UNITS)) { $skip++; continue; }
  }
  $keep[] = $kind === 'td' ? "$id\t$uk\t$ru" : "$id\t$uk\t$ru\t$ctx";
}
$head = file_get_contents(__DIR__ . "/prompt_$kind.txt");
@mkdir('aistudio'); $n = 0;
foreach (array_chunk($keep, $per) as $i => $ch) { $n++; file_put_contents(sprintf('aistudio/%s_p%02d.txt', $kind, $i + 1), $head . implode("\n", $ch) . "\n"); }
echo "$kind: kept " . count($keep) . ", skipped $skip, files $n\n";
