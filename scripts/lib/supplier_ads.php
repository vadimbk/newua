<?php
/**
 * Removes supplier advertising from product descriptions. Require it, never run it. lsphp74.
 *
 * Rules live in ../supplier_ads.tsv: scope, id, regex, replacement (tab separated, # starts a comment).
 *  - scope: upc prefix of the supplier (INT, GI, ...) or * for every product. Scoped rules keep the shop's own texts safe.
 *  - regex: PCRE without delimiters, matched against the text of one block (p, li, td, ...) with the tags taken out,
 *    entities stay as stored. A space in the regex matches any run of whitespace and &nbsp; (&amp;nbsp; in escaped rows).
 * Only text is removed, tags stay. Wrappers (p, span, strong, ...) that became empty because of the removal go too.
 */

function supplier_ads_rules() {
    static $rules = null;
    if ($rules !== null) return $rules;
    $rules = array();
    $lines = file(dirname(__DIR__) . '/supplier_ads.tsv', FILE_IGNORE_NEW_LINES);
    if (!$lines) throw new RuntimeException('supplier_ads.tsv is not readable');
    foreach ($lines as $n => $line) {
        if (trim($line) === '' || $line[0] === '#') continue;
        $c = explode("\t", $line);
        if (count($c) !== 4) throw new RuntimeException('supplier_ads.tsv line ' . ($n + 1) . ': 4 columns expected');
        $re = '~' . str_replace(array(' ', '&laquo;', '&raquo;'), array('(?:\s|&(?:amp;)?nbsp;)+', '&(?:amp;)?laquo;', '&(?:amp;)?raquo;'), $c[2]) . '~u';
        if (@preg_match($re, '') === false) throw new RuntimeException('supplier_ads.tsv line ' . ($n + 1) . ': bad regex');
        $rules[] = array('scope' => $c[0], 'id' => $c[1], 're' => $re, 'to' => $c[3]);
    }
    return $rules;
}

/** Supplier prefix of a upc: "INT-WT-0314" and "1INT-..." give INT, "MC41814" gives MC, "1RCS123, EMT-5" gives RCS. */
function supplier_ads_scope($upc) {
    foreach (explode(',', (string)$upc) as $u) if (preg_match('/^\s*1?([A-Z]+)(?:-|\d)/', $u, $m)) return $m[1];
    return '';
}

/** One block: $html has no block tags inside. Returns the new html, "\x01" marks every place where text was removed. */
function supplier_ads_block($html, $scope, &$removed) {
    foreach (supplier_ads_rules() as $r) {
        if ($r['scope'] !== '*' && $r['scope'] !== $scope) continue;
        $parts = preg_split('~(<!--.*?-->|<[^>]*>)~s', $html, -1, PREG_SPLIT_DELIM_CAPTURE);
        $text = '';
        foreach ($parts as $i => $p) if ($i % 2 === 0) $text .= $p;
        $found = preg_match_all($r['re'], $text, $m, PREG_OFFSET_CAPTURE);
        if ($found === false) throw new RuntimeException('regex failed: ' . $r['id']);
        if (!$found) continue;
        $cuts = array();
        foreach ($m[0] as $x) {
            if ($x[0] === '') continue;
            $cuts[] = array($x[1], $x[1] + strlen($x[0]));
            $removed[] = array($r['id'], $x[0]);
        }
        $out = ''; $pos = 0;
        foreach ($parts as $i => $p) {
            if ($i % 2 === 1) { $out .= $p; continue; }
            $end = $pos + strlen($p); $at = $pos;
            foreach ($cuts as $c) {
                $a = max($c[0], $pos); $b = min($c[1], $end);
                if ($a >= $b) continue;
                $out .= substr($p, $at - $pos, $a - $at) . "\x01" . ($a === $c[0] ? $r['to'] : '');
                $at = $b;
            }
            $out .= substr($p, $at - $pos);
            $pos = $end;
        }
        $html = $out;
    }
    return $html;
}

/** Returns the description without supplier advertising, byte for byte the same when there is none. */
function strip_supplier_ads($stored, $scope, &$removed = array()) {
    $removed = array();
    // some rows keep the markup HTML-escaped as a whole, with mixed quote entities; only &lt; and &gt; are turned into
    // brackets and back, which is exact while the row has no bracket of its own
    $escaped = strpos($stored, '<') === false && strpos($stored, '&lt;') !== false;
    if ($escaped && strpos($stored, '>') !== false) throw new RuntimeException('escaped row with a bare >');
    $html = $escaped ? str_replace(array('&lt;', '&gt;'), array('<', '>'), $stored) : $stored;
    if (strpos($html, "\x01") !== false) throw new RuntimeException('marker byte in the source text');
    $block = '~(</?(?:p|div|li|ul|ol|h[1-6]|table|thead|tbody|tr|td|th|section|article|blockquote|center)\b[^>]*>|<br\s*/?>)~i';
    $parts = preg_split($block, $html, -1, PREG_SPLIT_DELIM_CAPTURE);
    if ($parts === false) throw new RuntimeException('block split failed');
    foreach ($parts as $i => $p) if ($i % 2 === 0 && $p !== '') $parts[$i] = supplier_ads_block($p, $scope, $removed);
    $html = implode('', $parts);
    // CKEditor "magic line" widget saved into the supplier's HTML: a hidden red "Insert paragraph here" button
    $html = preg_replace('~<span contenteditable="false"[^>]*>(?:<span[^>]*>&(?:amp;)?nbsp;</span>){2}<span contenteditable="false"[^>]*'
        . 'title="Insert paragraph here"[^>]*>&(?:amp;)?crarr;</span></span>~', "\x01", $html, -1, $mc);
    if ($html === null) throw new RuntimeException('magic line cleanup failed');
    if ($mc) $removed[] = array('cke_magicline', 'Insert paragraph here');
    if (!$removed) return $stored;
    $sp = '(?:\s|&(?:amp;)?nbsp;)*';
    do {
        $html = preg_replace("~<(p|span|strong|b|em|i|u|li|h[1-6]|font)\\b[^>]*>$sp\x01(?:$sp\x01)*$sp</\\1>~i", "\x01", $html, -1, $n);
        if ($html === null) throw new RuntimeException('wrapper cleanup failed');
    } while ($n);
    // no space is left at the edge of a block, one space between two kept sentences
    $html = preg_replace(array("~\x01(?:$sp\x01)+~", "~\\s+\x01\\s+~", "~(>)\x01[ \\t]+~", "~[ \\t]+\x01(?=</)~", "~^\x01\\s+|\\s+\x01$~"),
        array("\x01", ' ', '$1', '', ''), $html);
    if ($html === null) throw new RuntimeException('space cleanup failed');
    $html = str_replace("\x01", '', $html);
    return $escaped ? str_replace(array('<', '>'), array('&lt;', '&gt;'), $html) : $html;
}
