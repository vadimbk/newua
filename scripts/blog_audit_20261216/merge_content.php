<?php
// Move useful content of a duplicate article into the article that stays (302 <- 309, 270 <- 331, 29 <- 36), RU and UK.
// Fragments come from fragments.json ({"2": {...}, "3": {...}}). Every anchor must occur exactly once, otherwise nothing is written.
// Usage: lsphp74 merge_content.php <config.php> <fragments.json> [--apply]
require __DIR__ . '/lib.php';
[$_, $cfg, $ff] = $argv; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $F = json_decode(file_get_contents($ff), true);
const MARK = '<div class="art-products"></div>';
$errors = [];
$once = function ($h, $needle, $what) use (&$errors) { $n = substr_count($h, $needle); if ($n !== 1) $errors[] = "$what: anchor found $n times"; return $n === 1; };
$fn = function ($h, $id, $l) use ($F, $once, &$errors) {
  $f = $F[(string)$l]; $tag = "$id/$l";
  if ($id === 302) { if ($once($h, MARK, "$tag mark")) $h = str_replace(MARK, $f['f1_302'] . "\n" . MARK, $h); }
  if ($id === 270) {
    $re = $l === 2 ? '~<li>Тип стабилизатора\..*?</li>~su' : '~<li>Тип стабілізатора\..*?</li>~su';
    if (preg_match_all($re, $h) === 1) $h = preg_replace($re, str_replace('$', '\\$', $f['f2_270_type']), $h, 1); else $errors[] = "$tag type li not found once";
    $p = strpos($h, '</ul>'); if ($p === false) $errors[] = "$tag no </ul>"; else $h = substr_replace($h, $f['f3_270_params'] . "\n</ul>", $p, 5);
    if ($once($h, MARK, "$tag mark")) $h = str_replace(MARK, $f['f4_270_connect'] . "\n" . MARK, $h);
  }
  if ($id === 29) { if ($once($h, MARK, "$tag mark")) $h = str_replace(MARK, $f['f5_29_examples'] . "\n" . MARK, $h); }
  return $h;
};
$st = blog_rewrite($db, $fn, false, "blogarticle_id in (302,270,29)");
if ($errors) { echo "ABORT:\n", implode("\n", $errors), "\n"; exit(1); }
if ($apply) $st = blog_rewrite($db, $fn, true, "blogarticle_id in (302,270,29)");
echo $apply ? "APPLIED " : "DRY RUN ", json_encode($st), "\n";
