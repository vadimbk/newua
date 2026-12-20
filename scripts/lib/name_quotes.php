<?php
/**
 * Inch signs and double quotes in supplier product names (plain text, before htmlspecialchars), attribute values
 * and description text (fix_desc_inches).
 *   9 "STORM -> 9" STORM, 3/8'' -> 3/8", 1/4 "-1/4" -> 1/4"-1/4"; typographic inch signs (U+201C, U+201D, U+2033)
 *   after a number and typographic double quote pairs (U+201E/U+201C ... U+201D) become straight quotes.
 * Words quoted with apostrophes ('Бабочка', '2 в 1') and quoted words after a number (1/2 "PHILIPS") are kept.
 * The same rules fixed the catalogue on 2026-12-20 (save/supplier_ads_20261220/names/build.py).
 * Used by intertool_import_new.php and gi_import_new.php; meta_title, meta_description and tag are built from the name.
 */
function fix_name_quotes($s) {
    return preg_replace('~^[\s\x{00a0}]+|[\s\x{00a0}]+$~u', '', fix_text_quotes($s));
}

/** fix_name_quotes() without trimming the edges (product tags keep their stored separators). */
function fix_text_quotes($s) {
    $d = '[\d\x{00bc}\x{00bd}\x{00be}]';
    // typographic inch signs after a number -> straight; low/high double quote pairs -> straight
    $s = preg_replace("~($d) ?[\x{201c}\x{201d}\x{2033}](?=[\p{L}\d])~u", '$1" ', $s);
    $s = preg_replace("~($d) ?[\x{201c}\x{201d}\x{2033}]~u", '$1"', $s);
    $s = preg_replace('~[\x{201e}\x{201c}]([^\x{201e}\x{201c}\x{201d}]{1,60})\x{201d}~u', '"$1"', $s);
    return fix_inch_marks($s);
}

/** Inch signs written with apostrophes or detached by a space (plain text; typographic signs are kept). */
function fix_inch_marks($s) {
    $d = '[\d\x{00bc}\x{00bd}\x{00be}]';
    // degree signs: angle minutes (1°20') are not inches; U+E000/U+E001 stand for &amp;deg;/&deg; in fix_desc_inches
    $deg = '[\x{00b0}\x{00ba}\x{02da}\x{e000}\x{e001}]';
    // hide words quoted with apostrophes: they are not inches
    $keep = array();
    $s = preg_replace_callback("~(?<![\p{L}\p{N}_;])'((?:\p{L}[^'&]{0,30}?\p{L})|\d+ в \d+)'(?![\p{L}\p{N}_])~u",
        function ($m) use (&$keep) { $keep[] = $m[0]; return "\x00" . (count($keep) - 1) . "\x00"; }, $s);
    $s = preg_replace("~(\d) '(?=до )~u", '$1" ', $s);
    // inch written as one or two apostrophes after a number or fraction
    $s = preg_replace("~(?<!$deg)(?<!$deg\d)(\d(?:[.,/]\d+)?) ?(?:''|')(?=\d)~u", '$1" ', $s);
    $s = preg_replace("~(?<!$deg)(?<!$deg\d)(\d(?:[.,/]\d+)?) ?(?:''|')(?!\p{L})~u", '$1"', $s);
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
    return $s;
}

/**
 * fix_inch_marks() on the text between tags of a stored description (plain or HTML-escaped as a whole);
 * tags, attributes, scripts and styles are kept. A text node is rewritten only when its text changes; its quotes then
 * take the first form found in that node (&quot;, &#39;, raw...). Byte for byte the same when nothing changes.
 */
function fix_desc_inches($stored) {
    $escaped = strpos($stored, '<') === false && strpos($stored, '&lt;') !== false;
    if ($escaped && strpos($stored, '>') !== false) return $stored;
    $html = $escaped ? str_replace(array('&lt;', '&gt;'), array('<', '>'), $stored) : $stored;
    $parts = preg_split('~(<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<[^>]*>)~is', $html, -1, PREG_SPLIT_DELIM_CAPTURE);
    if ($parts === false) return $stored;
    $dq = array('&amp;quot;', '&amp;#34;', '&quot;', '&#34;', '"');
    $sq = array('&amp;#039;', '&amp;#39;', '&#039;', '&#39;', "'");
    $changed = false;
    foreach ($parts as $i => $t) {
        if ($i % 2 || !preg_match('~\d~', $t)) continue;
        $pua = array("\u{e000}", "\u{e001}");
        if (strpos($t, $pua[0]) !== false || strpos($t, $pua[1]) !== false) continue;
        $u = str_replace(array('&amp;deg;', '&deg;'), $pua, str_replace($sq, "'", str_replace($dq, '"', $t)));
        // rules can feed each other (1 / 4 ' -> 1 / 4" -> 1/4"): repeat until stable
        $f = $u; $k = 0;
        do { $prev = $f; $f = fix_inch_marks($f); } while ($f !== $prev && ++$k < 5);
        if ($f === $u) continue;
        $f = str_replace($pua, array('&amp;deg;', '&deg;'), $f);
        $form = function ($forms, $default) use ($t) {
            $best = null; $at = PHP_INT_MAX;
            foreach ($forms as $x) { $p = strpos($t, $x); if ($p !== false && $p < $at) { $at = $p; $best = $x; } }
            return $best === null ? $default : $best;
        };
        $parts[$i] = str_replace(array('"', "'"), array($form($dq, $escaped ? '&quot;' : '"'), $form($sq, "'")), $f);
        $changed = true;
    }
    if (!$changed) return $stored;
    $html = implode('', $parts);
    return $escaped ? str_replace(array('<', '>'), array('&lt;', '&gt;'), $html) : $html;
}
