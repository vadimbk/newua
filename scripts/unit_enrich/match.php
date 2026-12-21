<?php
/** Match shop cards to the models of models.json. match.php <dir> <cards.tsv: product_id, name_ru> -> <dir>/match.tsv */
$dir = $argv[1]; $D = json_decode(file_get_contents("$dir/models.json"), true);
function lat($s) { return strtr($s, array('А' => 'A', 'В' => 'B', 'Е' => 'E', 'К' => 'K', 'М' => 'M', 'Н' => 'H', 'О' => 'O', 'Р' => 'P', 'С' => 'C', 'Т' => 'T', 'Х' => 'X')); }
function mk($s) { return preg_replace('/[\s\-_]+/', '', strtoupper(trim($s))); }
/** model named in a card title */
function card_model($n) {
    $m = card_model0($n); if ($m !== '' && preg_match('/' . preg_quote($m, '/') . '[\s\-]*(MAX|PRO|KIT|LOAD|MINI|DUAL)\b/i', lat($n), $q)) $m .= strtoupper($q[1]);
    return $m;
}
function card_model0($n) {
    $n = html_entity_decode($n, ENT_QUOTES, 'UTF-8'); $n = lat($n); $n = preg_replace('/UNI-?T(?=[A-Z]{2,3}\d)/i', 'UNI-T ', $n); $n = preg_replace('/\bUNI-T\b/i', ' ', $n);
    $n = preg_replace('/\(\s*аналог.*?\)/ui', ' ', $n); $n = preg_replace('~\bдля\s+UT\S*~ui', ' ', $n);
    if (preg_match('/\((UTD?[A-Z]?\d[\w+\-]*)\)/i', $n, $m) && preg_match('/\bUTD?M\s?1/i', $n)) return $m[1];
    if (preg_match('~\b((?:UT[A-Z]{0,2}|UT-[A-Z](?=\d)|UTi|LM|LD|UPO|MSO|UDP|USG|UAP)[ \-]?[A-Z]{0,2}\d[\w+]*(?:-[\w+]+)*)~iu', $n, $m)) return $m[1];
    if (preg_match('/\b(A\d\d\w*)/', $n, $m)) return $m[1];
    return '';
}
$ix = array(); foreach ($D as $k => $p) foreach ($p['models'] as $m => $r) { $c = 0; foreach ($r as $x) if ($x[3] !== '') $c++; $ix[mk($m)][] = array($k, $m, $c); }
foreach ($D as $k => $p) if (!$p['models']) { $l = !empty($p['listed']) ? $p['listed'] : (preg_match('/^((?:UT[A-Z]*|LM|LD|A)[\- ]?[A-Z]?\d[\w+\-]*(?: KIT\b)?)/i', $p['title'], $q) ? array($q[1]) : array()); foreach ($l as $m) $ix[mk($m)][] = array($k, $m, 0); }
$o = array(); $s = array();
foreach (file($argv[2], FILE_IGNORE_NEW_LINES) as $l) { list($pid, $name) = explode("\t", $l); $m = card_model($name); $k = mk($m); $hit = isset($ix[$k]) ? $ix[$k] : array(); $how = $hit ? 'exact' : 'none';
    if ($k === 'UTL8512B+') $hit = array_values(array_filter($hit, function ($h) { return $h[0] === 'i/UTL8500X+'; })); // the 300 W version has the same name, our card is the 400 W one
    usort($hit, function ($a, $b) { return $b[2] - $a[2]; });
    @$s[$how . ($hit && !$hit[0][2] ? ' no table' : '')]++; $o[] = implode("\t", array($pid, $m, $how, implode(' ', array_map(function ($h) { return "$h[0]=$h[1]=$h[2]"; }, array_map(function ($h) { return array(str_replace(' ', '', $h[0]), str_replace(' ', '', $h[1]), $h[2]); }, $hit))), $name)); }
file_put_contents("$dir/match.tsv", implode("\n", $o) . "\n"); echo json_encode($s), "\n";
