<?php
/* Write ui_changes.json into the uk-ua language files and their copies in the modification cache.
   usage: apply_lang.php <site root> <backup dir> [--apply]
   A value that is neither the expected old one nor already the new one stops the run. */
list(, $root, $bak) = $argv; $apply = in_array('--apply', $argv);
$ch = json_decode(file_get_contents(__DIR__ . '/ui_changes.json'), true);
/* removed on prod 2026-08-03 with the closed radio-market shop */
$gone = array('information/contact.php#text_name_store_1', 'information/contact.php#text_name_store_2');
$norm = function ($s) { return trim(preg_replace('/\s+/u', ' ', str_replace('&#39;', "'", $s))); };
$files = array(); foreach ($ch as $k => $r) { list($f, $key) = explode('#', $k); $files[$f][$key] = $r; }
$plan = array(); $n = 0; $done = 0; $stop = 0; $kept = 0;
foreach (array('html/catalog/language/uk-ua/', 'storage/modification/catalog/language/uk-ua/') as $base) foreach ($files as $f => $keys) {
  $path = "$root/$base$f"; if (!is_file($path)) continue;
  $t = token_get_all(file_get_contents($path)); $out = ''; $seen = array(); $c = count($t);
  $sig = function ($i, $d = 1) use ($t, $c) { for ($i += $d; $i < $c && is_array($t[$i]) && in_array($t[$i][0], array(T_WHITESPACE, T_COMMENT)); $i += $d); return $i; };
  for ($i = 0; $i < $c; $i++) {
    if (is_array($t[$i]) && $t[$i][0] == T_VARIABLE && $t[$i][1] == '$_') {
      $a = $sig($i); $b = $sig($a); $e = $sig($b); $q = $sig($e); $v = $sig($q); $z = $sig($v);
      if ($t[$a] === '[' && is_array($t[$b]) && $t[$b][0] == T_CONSTANT_ENCAPSED_STRING && $t[$e] === ']' && $t[$q] === '=') {
        $key = trim($t[$b][1], "'\"");
        if (isset($keys[$key])) {
          if (!is_array($t[$v]) || $t[$v][0] != T_CONSTANT_ENCAPSED_STRING || $t[$z] !== ';') { echo "NOT A PLAIN STRING $base$f#$key\n"; $stop++; }
          else {
            $cur = eval('return ' . $t[$v][1] . ';'); $r = $keys[$key]; $new = $r['new'];
            if (strpos($r['old'], '&#39;') !== false) $new = str_replace("'", '&#39;', $new);
            if ($norm($cur) === $norm($new)) $done++;
            elseif ($norm($cur) !== $norm($r['old'])) { echo "DIFFERENT $base$f#$key: ", mb_substr($norm($cur), 0, 120), "\n"; if ($base[0] == 'h') $stop++; else $kept++; }
            else { preg_match('/^\s*/', $cur, $l); preg_match('/\s*$/', $cur, $e2);
              $lit = $l[0] . trim($new) . $e2[0]; if ($r['new'] === '') $lit = '';
              $t[$v][1] = "'" . str_replace(array('\\', "'"), array('\\\\', "\\'"), $lit) . "'"; $n++; }
          }
          $seen[$key] = 1;
        }
      }
    }
  }
  foreach ($t as $x) $out .= is_array($x) ? $x[1] : $x;
  if ($base[0] == 'h') foreach ($keys as $key => $r) if (!isset($seen[$key])) { echo "NO KEY $base$f#$key\n"; if (!in_array("$f#$key", $gone)) $stop++; }
  $plan["$base$f"] = $out;
}
echo ($apply ? 'APPLY' : 'DRY'), ": to change $n, already new $done, kept as is in the modification cache $kept, problems $stop\n";
if ($stop) exit(1);
if ($apply) foreach ($plan as $rel => $out) {
  if (file_get_contents("$root/$rel") === $out) continue;
  if (!is_dir(dirname("$bak/$rel"))) mkdir(dirname("$bak/$rel"), 0775, true);
  if (!is_file("$bak/$rel")) copy("$root/$rel", "$bak/$rel");
  file_put_contents("$root/$rel", $out);
}
