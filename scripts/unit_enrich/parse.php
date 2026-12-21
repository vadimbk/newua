<?php
/**
 * Parse saved product pages of the UNI-T sites into facts per model. lsphp74.
 *   parse.php <dir>   - reads <dir>/pages/{m,w,i}/*.html, writes <dir>/models.json
 * m = meters.uni-trend.com, w = www.uni-trend.com (spec table with a column per model), i = instruments.uni-trend.com (model block).
 */
$dir = $argv[1]; libxml_use_internal_errors(true); $OUT = array(); $LOG = array();
function t($n) { return trim(preg_replace('/[\s\x{00A0}\x{200B}\x{FEFF}]+/u', ' ', $n->textContent)); }
function mk($s) { return preg_replace('/[\s\-_]+/', '', strtoupper(trim(str_replace(array('（', '）'), array('(', ')'), $s)))); }
/** "UT205A+/206A+", "UT58A/B/C", "UT33A+, UT33B+" -> list of full model names */
function models_of($s) {
    if (preg_match('/^(?:Range|Model|Accuracy)\s*\((UT[^()]+)\)$/', trim($s), $q)) $s = $q[1]; // "Range (UT278D)"
    $o = array(); $base = '';
    foreach (preg_split('~\s*[/,&、;]\s*|\s+and\s+|\s{2,}~u', trim($s)) as $p) {
        $p = trim(preg_replace('/\(.*?\)/', '', $p)); $p = trim(preg_replace('/\b(Series|New|Product)\b/i', '', $p)); if ($p === '') continue;
        if (preg_match('/^(UT[A-Z]{0,3}|UTi|LM|LD|UPO|MSO|UDP|UAP|USG|IDMM|IENV)[\s\-]?[A-Z]{0,2}\d/i', $p) || preg_match('/^(A\d\d[A-Z]*|2117R|iDMM|iENV)/i', $p)) { $base = $p; $o[] = $p; }
        elseif ($base !== '' && preg_match('/^\d+[A-Z+\-]*$/i', $p)) $o[] = preg_replace('/\d.*$/', '', $base) . $p;
        elseif ($base !== '' && preg_match('/^[A-Z]{1,3}\+?$/i', $p) && preg_match('/^(.*\d)[A-Z+]*$/i', $base, $m)) $o[] = $m[1] . $p;
        else return array();
    }
    return $o;
}
/** table -> grid with colspan/rowspan expanded; each cell array(text, spanned) */
function grid($tb) {
    $g = array(); $r = 0;
    foreach ($tb->getElementsByTagName('tr') as $tr) {
        $c = 0; if (!isset($g[$r])) $g[$r] = array();
        foreach ($tr->childNodes as $td) { if (!($td instanceof DOMElement) || !in_array($td->tagName, array('td', 'th'))) continue;
            while (isset($g[$r][$c])) $c++;
            $cs = max(1, (int)$td->getAttribute('colspan')); $rs = max(1, (int)$td->getAttribute('rowspan')); $x = t($td);
            for ($i = 0; $i < $rs; $i++) for ($j = 0; $j < $cs; $j++) $g[$r + $i][$c + $j] = array($x, $cs, $j, $i);
            $c += $cs; }
        ksort($g[$r]); $r++;
    }
    return array_slice($g, 0, $r);
}
foreach (array('m', 'w', 'i') as $src) foreach (glob("$dir/pages/$src/*.html") as $f) {
    $h = file_get_contents($f); $slug = basename($f, '.html');
    $d = new DOMDocument(); $d->loadHTML('<?xml encoding="utf-8"?>' . $h); $x = new DOMXPath($d);
    foreach (iterator_to_array($x->query('//script|//style|//noscript|//svg')) as $n) $n->parentNode->removeChild($n);
    $P = array('src' => $src, 'slug' => $slug, 'title' => '', 'intro' => '', 'features' => array(), 'imgs' => array(), 'models' => array(), 'disc' => false);
    if ($src === 'i') {
        $txt = array(); $im = array();
        foreach ($x->query('//text()[normalize-space()]|//img') as $n) { if ($n instanceof DOMElement) { $s = $n->getAttribute('src'); if (strpos($s, 'uploads/image')) $txt[] = '[IMG]' . $s . '|' . trim($n->getAttribute('alt')); } else $txt[] = t($n); }
        foreach ($x->query('//a[contains(@href,"uploads/image")]') as $a) $im[] = array($a->getAttribute('href'), '');
        $P['imgs'] = $im; $n = count($txt);
        $gq = array_keys($txt, 'Get Quote'); if ($gq) { $P['title'] = $txt[$gq[0] + 1]; $P['intro'] = $txt[$gq[0] + 2]; }
        $f1 = array_search('FAQS', $txt); $m1 = array_keys($txt, 'MODEL');
        if ($f1 !== false && count($m1) >= 3) for ($i = $f1 + 1; $i < $m1[1]; $i++) if (strpos($txt[$i], '[IMG]') !== 0) $P['features'][] = $txt[$i];
        $cur = ''; if ($m1) for ($i = end($m1) + 1; $i < $n && $txt[$i] !== 'Compare'; $i++) {
            $s = $txt[$i];
            if (in_array($s, array('Get a Quote', 'Add to Compare', 'Del Compare'))) continue;
            if (preg_match('/^([A-Z][A-Z0-9 .,&\/()\-]+)：\s*(.*)$/u', $s, $q) && $cur !== '') $P['models'][$cur][] = array('', $q[1], '', $q[2]);
            elseif (strpos($s, '：') === false && models_of($s)) $cur = $s; elseif ($cur !== '' && $P['models'][$cur]) { $k = count($P['models'][$cur]) - 1; $P['models'][$cur][$k][3] = trim($P['models'][$cur][$k][3] . ' ' . $s); } }
        if (preg_match_all('~(https?://[^" ]*uploads/attach/[^" ]*\.pdf)~', $h, $q)) $P['pdf'] = array_values(array_unique($q[1]));
    } else {
        $ti = $x->query('//h1|//h2[contains(@class,"product_title")]'); if ($ti->length) $P['title'] = t($ti->item(0));
        $sd = $x->query('//div[contains(@class,"woocommerce-product-details__short-description")]'); if ($sd->length) $P['intro'] = t($sd->item(0));
        foreach ($x->query('//a[contains(@href,"/uploads/")]') as $a) { $u = $a->getAttribute('href'); if (preg_match('/\.(jpe?g|png|webp)$/i', $u) && !preg_match('/icon|language|more|UNIT-|Getaquote|stechsupport/i', basename($u))) $P['imgs'][$u] = 1; }
        $P['imgs'] = array_map(function ($u) { return array($u, basename($u)); }, array_keys($P['imgs']));
        foreach ($x->query('//*[@id="Applications"]//img') as $im) { $u = $im->getAttribute('data-src') ?: $im->getAttribute('src'); if (strpos($u, '/uploads/')) $P['app'][] = array($u, trim($im->getAttribute('alt'))); }
        $P['disc'] = (bool)$x->query('//span[contains(@class,"posted_in")]//a[contains(.,"Discontinued")]')->length;
        foreach ($x->query('//span[contains(@class,"posted_in")]//a') as $a) $P['cat'][] = t($a);
        $tabs = $x->query('//*[@id="tab-description"]'); $root = $tabs->length ? $tabs->item(0) : $d->documentElement;
        // features: lines between "Features of" and "Specifications of"
        $on = false; foreach ($x->query('.//text()[normalize-space()]', $root) as $n) { $s = t($n); if (preg_match('/^Features of /', $s)) { $on = true; continue; } if (preg_match('/^(Specifications?( of .*)?|Applications( of .*)?|Docs & Software)$/', $s)) $on = false; if ($on && !$x->query('ancestor::table', $n)->length) $P['features'][] = $s; }
        foreach ($x->query('.//table', $root) as $tb) {
            $g = grid($tb); if (!$g || !isset($g[0][0]) || $g[0][0][0] === 'Cookie') continue;
            // header row: first row where some cell is a model list
            $hr = -1; $mc = array();
            foreach (array_slice($g, 0, 4, true) as $i => $r) { $c = array(); foreach ($r as $j => $cell) if ($j > 0 && ($ms = models_of($cell[0]))) $c[$j] = $ms; if ($c) { $hr = $i; $mc = $c; break; } }
            $sec = ''; $rows = array();
            foreach ($g as $i => $r) { if ($i <= $hr) continue;
                $p = $r[0][0]; if ($r[0][1] >= count($r) && count($r) > 1 || count($r) === 1) { $sec = $p; continue; }
                $rows[] = array($sec, $r); }
            if ($hr >= 0) { $first = min(array_keys($mc));
                foreach ($mc as $j => $ms) foreach ($ms as $m) foreach ($rows as $q) { $r = $q[1]; $rg = array(); for ($k = 1; $k < $first; $k++) if (isset($r[$k]) && $r[$k][0] !== '' && !($r[$k][1] > 1 && $r[$k][1] > $first - 1 - $r[$k][2] + 0 && $k + $r[$k][1] > $first)) $rg[] = $r[$k][0];
                    $v = isset($r[$j]) ? $r[$j][0] : ''; $P['models'][$m][] = array($q[0], $r[0][0], implode(' / ', array_unique($rg)), $v); }
            } else { $P['plain'][] = array_map(function ($r) { return array_map(function ($c) { return $c[0]; }, $r); }, $g); }
        }
    }
    if (!$P['models'] && preg_match('/Models? in.*?:\s*(.+)$/i', $P['intro'], $q)) $P['listed'] = models_of(rtrim($q[1], '.'));
    $OUT["$src/$slug"] = $P;
}
file_put_contents("$dir/models.json", json_encode($OUT, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
$n = array(); foreach ($OUT as $k => $p) { $n[$k[0]] = array_map(null, isset($n[$k[0]]) ? $n[$k[0]] : array(0, 0, 0)); $n[$k[0]][0]++; $n[$k[0]][1] += count($p['models']); if (!$p['models']) $n[$k[0]][2]++; }
echo json_encode($n), "\n"; foreach ($OUT as $k => $p) if (!$p['models']) echo "no model columns: $k | $p[title] | tables " . (isset($p['plain']) ? json_encode(array_map(function ($t) { return array_slice($t, 0, 2); }, $p['plain']), JSON_UNESCAPED_UNICODE) : 0) . "\n";
