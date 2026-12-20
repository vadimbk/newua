<?php
/**
 * Inch signs and double quotes in supplier product names (plain text, before htmlspecialchars).
 *   9 "STORM -> 9" STORM, 3/8'' -> 3/8", 1/4 "-1/4" -> 1/4"-1/4"; typographic inch signs (U+201C, U+201D, U+2033)
 *   after a number and typographic double quote pairs (U+201E/U+201C ... U+201D) become straight quotes.
 * Words quoted with apostrophes ('Бабочка', '2 в 1') and quoted words after a number (1/2 "PHILIPS") are kept.
 * The same rules fixed the catalogue on 2026-12-20 (save/supplier_ads_20261220/names/build.py).
 * Used by intertool_import_new.php and gi_import_new.php; meta_title, meta_description and tag are built from the name.
 */
function fix_name_quotes($s) {
    $d = '[\d\x{00bc}\x{00bd}\x{00be}]';
    // typographic inch signs after a number -> straight; low/high double quote pairs -> straight
    $s = preg_replace("~($d) ?[\x{201c}\x{201d}\x{2033}](?=[\p{L}\d])~u", '$1" ', $s);
    $s = preg_replace("~($d) ?[\x{201c}\x{201d}\x{2033}]~u", '$1"', $s);
    $s = preg_replace('~[\x{201e}\x{201c}]([^\x{201e}\x{201c}\x{201d}]{1,60})\x{201d}~u', '"$1"', $s);
    // hide words quoted with apostrophes: they are not inches
    $keep = array();
    $s = preg_replace_callback("~(?<![\p{L}\p{N}_;])'((?:\p{L}[^'&]{0,30}?\p{L})|\d+ в \d+)'(?![\p{L}\p{N}_])~u",
        function ($m) use (&$keep) { $keep[] = $m[0]; return "\x00" . (count($keep) - 1) . "\x00"; }, $s);
    $s = preg_replace("~(\d) '(?=до )~u", '$1" ', $s);
    // inch written as one or two apostrophes after a number or fraction
    $s = preg_replace("~(\d(?:[.,/]\d+)?) ?(?:''|')(?=\d)~u", '$1" ', $s);
    $s = preg_replace("~(\d(?:[.,/]\d+)?) ?(?:''|')(?!\p{L})~u", '$1"', $s);
    $s = preg_replace('~"&(?=[\s\d])~u', '" &', $s);
    $s = preg_replace('~(" &)(\d)~u', '$1 $2', $s);
    $s = preg_replace("~(\d) (?:''|')(?=[A-ZА-ЯІЇЄ])~u", '$1" ', $s);
    // a space between a number and the inch sign
    $s = preg_replace("~($d) \"(?=[\s.,;)&]|$)~u", '$1"', $s);
    // an inch sign after a fraction glued to the next word, but not an opening quote of a quoted word
    $s = preg_replace('~(\d/\d+) "(?=\p{L})(?!\p{L}[^"\d]*")~u', '$1" ', $s);
    $s = preg_replace('~(\d) / (\d+(?:[.,]\d+)?")~u', '$1/$2', $s);
    $s = preg_replace("~($d) \"(?=[-/x\x{00d7})*])~u", '$1"', $s);
    // "N "Word": inch sign after a space, glued to the next token, when no quoted word closes later
    $s = preg_replace("~($d(?:[.,/]\d+)?) \"(?=[\p{L}\p{N}(])(?!(?:(?!\").)*\p{L}\")~u", '$1" ', $s);
    $s = preg_replace_callback('~\x00(\d+)\x00~', function ($m) use ($keep) { return $keep[(int)$m[1]]; }, $s);
    return preg_replace('~^[\s\x{00a0}]+|[\s\x{00a0}]+$~u', '', $s);
}
