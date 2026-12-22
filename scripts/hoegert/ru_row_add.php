<?php
/**
 * Adds the missing description row (oc_product_description, RU or UK) and the SEO keyword of that language to a HOEGERT card that
 * has one language only, copied from a size sibling with the size replaced. lsphp74.
 *   ru_row_add.php auto     --config=<config.php> --journal=<file.json> [--translations=<tsv>] [--dry-run]   - finds the cards and their siblings itself;
 *                           --translations (product_id, language_id, name; lang_complete.py writes it from AI Studio) gives the name of a
 *                           card without a size sibling: the row gets that name, meta fields from the shop templates and a keyword from the name
 *   ru_row_add.php add      --config=<config.php> --tsv=<rules> --journal=<file.json> [--dry-run]
 *   ru_row_add.php rollback --config=<config.php> --journal=<file.json>
 * TSV: product_id, donor product_id, donor size ("XL / 2XL"), card size ("3XL / 4XL"). The dashed form of the size ("XL-2XL")
 * and the lower-case keyword form ("xl-2xl") are replaced too.
 * auto: a donor is a card whose article is <base>-<other size> and whose name in the language the card has, with the size replaced,
 * is exactly the card's name. A card without such a donor is printed as a defect (its name needs a translation) and left alone.
 * The price in meta_description is taken from the card's own row of the other language. The description stays empty:
 * hoegert_db.php writes it with the attributes and photos (run build/content for the card, then plan/apply). One transaction.
 */
require_once __DIR__ . '/../lib/import_common.php';
$TD = dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/'; require_once $TD . 'ukr.php'; require_once $TD . 'rus.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) {
        $l = isset($r['lang']) ? (int)$r['lang'] : 2;
        q($m, 'DELETE FROM oc_product_description WHERE product_id=' . (int)$r['product_id'] . " AND language_id=$l");
        if ($r['seo_url_id']) q($m, 'DELETE FROM oc_seo_url WHERE seo_url_id=' . (int)$r['seo_url_id'] . " AND language_id=$l");
    }
    q($m, 'COMMIT'); say(count($J) . ' cards rolled back'); exit;
}
$art = function ($name) { return preg_match('/\(([^()]+)\)\s*$/u', oc_plain($name), $x) ? trim($x[1]) : ''; };
$forms = function ($from, $to) {   // size as in the name, dashed as in the article
    return array($from => $to, str_replace(' / ', '-', $from) => str_replace(' / ', '-', $to));
};
/** Replace whole size tokens only (never "2" inside "12 мм"); a size must hold a letter. */
$swap = function ($text, $rep, $lower = false) {
    foreach ($rep as $a => $b) {
        if (!preg_match('/\pL/u', $a)) throw new RuntimeException("size '$a' has no letter: not replaced");
        if ($lower) { $a = mb_strtolower($a); $b = mb_strtolower($b); }
        $text = preg_replace('/(?<![\pL\pN])' . preg_quote($a, '/') . '(?![\pL\pN])/u', $b, $text);
    }
    return $text;
};

/** auto: cards of manufacturer 832 / upc BOC- without a row in one language, and their donors */
function find_rules($m, $art, $forms) {   // $forms: size forms; sizes without a letter are never used
    $C = array();
    foreach (rows($m, "SELECT p.product_id, d.language_id, d.name FROM oc_product p JOIN oc_product_description d USING(product_id)
                       WHERE (p.manufacturer_id=832 OR p.upc LIKE '%BOC-%') AND d.language_id IN (2,3)") as $r) $C[(int)$r['product_id']][(int)$r['language_id']] = $r['name'];
    $byart = array(); foreach ($C as $pid => $n) if (count($n) === 2) foreach ($n as $name) { $a = $art($name); if ($a !== '') $byart[strtoupper($a)][$pid] = true; }
    $rules = array(); $defects = array();
    foreach ($C as $pid => $n) {
        if (count($n) === 2) continue;
        $have = (int)key($n); $miss = $have === 2 ? 3 : 2; $a = $art($n[$have]); $found = null;
        for ($i = strrpos($a, '-'); $a !== '' && $i !== false && !$found; $i = $i > 0 ? strrpos(substr($a, 0, $i), '-') : false) {
            $base = substr($a, 0, $i); $size = substr($a, $i + 1);
            foreach ($byart as $da => $pids) {
                if (strpos($da, strtoupper($base) . '-') !== 0) continue;
                foreach (array_keys($pids) as $d) {
                    $dsize = substr($art($C[$d][$have]), strlen($base) + 1); if ($dsize === '' || strtoupper($dsize) === strtoupper($size)) continue;
                    $from = str_replace('-', ' / ', $dsize); $to = str_replace('-', ' / ', $size);
                    foreach (array(array($from, $to), array($dsize, $size)) as $ft)   // "XL / 2XL" in the name, or the size as in the article
                        if (preg_match('/\pL/u', $ft[0]) && preg_match('/\pL/u', $ft[1]) && substr_count($C[$d][$have], $ft[0]) >= 1 && strtr($C[$d][$have], $forms($ft[0], $ft[1])) === $n[$have] && substr_count($C[$d][$miss], $ft[0]) === 1) { $found = array($pid, $d, $ft[0], $ft[1], $miss); break 3; }
                }
            }
        }
        if ($found) $rules[] = $found; else $defects[] = "$pid\t$miss\t" . oc_plain($n[$have]) . "\tno size sibling: the " . ($miss === 2 ? 'RU' : 'UK') . ' name needs a translation';
    }
    return array($rules, $defects);
}

/** A row in language $l from the card's own row in the other language, with the translated name; returns the journal entry. */
function add_translated($m, $pid, $l, $name, $art) {
    $other = $l === 2 ? 3 : 2;
    if (rows($m, "SELECT 1 FROM oc_product_description WHERE product_id=$pid AND language_id=$l")) throw new RuntimeException("$pid: row $l exists");
    $own = rows($m, "SELECT * FROM oc_product_description WHERE product_id=$pid AND language_id=$other"); if (!$own) throw new RuntimeException("$pid: no row $other");
    $own = $own[0];
    if ($art(oc($name)) === '' || $art(oc($name)) !== $art($own['name'])) throw new RuntimeException("$pid: the translation lost the article: $name");
    if (preg_match($l === 2 ? '/[іїєґІЇЄҐ]/u' : '/[ыэъёЫЭЪЁ]/u', $name)) throw new RuntimeException("$pid: the translation holds letters of the other language: $name");
    $price = preg_match('/за (\d+(?:[.,]\d+)?)\s*грн/u', oc_plain($own['meta_description']), $pu) ? $pu[1]
           : (string)round((float)rows($m, "SELECT price FROM oc_product WHERE product_id=$pid")[0]['price'] * 45);
    $new = $own;
    foreach (array('tag', 'meta_keyword', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title', 'tab_title', 'description') as $f) $new[$f] = '';
    $new['language_id'] = $l; $new['name'] = oc($name);
    $new['meta_title'] = oc(mb_substr($l === 2 ? "$name - купить по самым низким ценам в Украине" : "$name - купити за найнижчими цінами в Україні", 0, 255));
    $new['meta_description'] = oc(mb_substr($l === 2
        ? "Купить $name за $price грн ✈ Быстрая доставка по Киеву и всей Украине ⮞ Доступные цены на инструменты ⮞ Быстрое оформление заказа"
        : "Купити $name за $price грн у Києві та в усій Україні ✈ Швидка доставка ⮞ Доступні ціни на інструменти ⮞ Швидке оформлення замовлення", 0, 255));
    $cols = array(); $vals = array(); foreach ($new as $k => $v) { $cols[] = "`$k`"; $vals[] = e($m, $v); }
    q($m, 'INSERT INTO oc_product_description (' . implode(', ', $cols) . ') VALUES (' . implode(', ', $vals) . ')');
    $sid = 0; $kw = '';
    if (!rows($m, "SELECT 1 FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=$l")) {
        $fn = $l === 2 ? 'sug_translit_rus' : 'sug_translit_ukr';
        $base = trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($fn($name))), '-'); $kw = $base; $i = 2;
        if ($base === '') throw new RuntimeException("$pid: empty keyword");
        while (rows($m, 'SELECT 1 FROM oc_seo_url WHERE keyword=' . e($m, $kw))) { $kw = "$base-$i"; $i++; }
        q($m, "INSERT INTO oc_seo_url (store_id, language_id, query, keyword) VALUES (0, $l, 'product_id=$pid', " . e($m, $kw) . ')');
        $sid = (int)mysqli_insert_id($m);
    }
    say("$pid ($l translated): $name  |  $kw  |  " . oc_plain($new['meta_description']));
    return array('product_id' => $pid, 'lang' => $l, 'donor' => 0, 'seo_url_id' => $sid, 'keyword' => $kw, 'name' => $name);
}

if ($o['_cmd'] === 'auto') {
    list($R, $defects) = find_rules($m, $art, $forms);
    $T = array();
    if (isset($o['translations'])) foreach (file($o['translations'], FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) { $x = explode("\t", $l); if (count($x) === 3) $T[(int)$x[0] . '/' . (int)$x[1]] = trim($x[2]); }
    foreach ($defects as $i => $d) { $x = explode("\t", $d); if (isset($T[$x[0] . '/' . $x[1]])) { $R[] = array((int)$x[0], 0, '', $T[$x[0] . '/' . $x[1]], (int)$x[1]); unset($defects[$i]); } }
    foreach ($defects as $d) say("DEFECT\t$d");
    if (!$R) { say('no card to complete' . ($defects ? ', ' . count($defects) . ' defects' : '')); exit; }
} elseif ($o['_cmd'] === 'add') {
    $R = array();
    foreach (file(need($o, 'tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) {
        if ($l[0] === '#') continue; $x = explode("\t", $l); if (count($x) !== 4) fail("bad line: $l");
        $R[] = array((int)$x[0], (int)$x[1], $x[2], $x[3], 2);
    }
} else fail('auto | add | rollback');

$F = array('name', 'tag', 'meta_title', 'meta_description', 'meta_keyword', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title', 'tab_title');
q($m, 'START TRANSACTION'); $J = array();
try {
    foreach ($R as $r) {
        list($pid, $donor, $from, $to, $l) = $r; $other = $l === 2 ? 3 : 2;
        if ($donor === 0) { $J[] = add_translated($m, $pid, $l, $to, $art); continue; }   // no size sibling: the translated name ($to)
        $rep = $forms($from, $to); $krep = array(str_replace(' / ', '-', $from) => str_replace(' / ', '-', $to));
        if (rows($m, "SELECT 1 FROM oc_product_description WHERE product_id=$pid AND language_id=$l")) throw new RuntimeException("$pid: row $l exists");
        $own = rows($m, "SELECT name, meta_description FROM oc_product_description WHERE product_id=$pid AND language_id=$other"); if (!$own) throw new RuntimeException("$pid: no row $other");
        $d = rows($m, "SELECT * FROM oc_product_description WHERE product_id=$donor AND language_id=$l"); if (!$d) throw new RuntimeException("$donor: no row $l");
        $d = $d[0]; if (substr_count($d['name'], $from) !== 1) throw new RuntimeException("$donor: '$from' is not once in the name");
        $new = $d; $new['product_id'] = $pid; $new['description'] = '';
        foreach ($F as $f) $new[$f] = $swap($d[$f], $rep);
        if ($art($new['name']) === '' || $art($new['name']) !== $art($own[0]['name'])) throw new RuntimeException("$pid: article differs: " . $new['name'] . ' / ' . $own[0]['name']);
        if (preg_match('/за \d+(?:[.,]\d+)?\s*грн/u', $d['meta_description'])) {
            if (!preg_match('/за (\d+(?:[.,]\d+)?)\s*грн/u', $own[0]['meta_description'], $pu)) throw new RuntimeException("$pid: no price in the meta of row $other");
            $new['meta_description'] = preg_replace('/за \d+(?:[.,]\d+)?(\s*)грн/u', 'за ' . $pu[1] . '$1грн', $new['meta_description'], -1, $n); if ($n !== 1) throw new RuntimeException("$pid: price not once in the meta");
        }
        $cols = array(); $vals = array(); foreach ($new as $k => $v) { $cols[] = "`$k`"; $vals[] = e($m, $v); }
        q($m, 'INSERT INTO oc_product_description (' . implode(', ', $cols) . ') VALUES (' . implode(', ', $vals) . ')');
        $sid = 0; $kw = '';
        if (!rows($m, "SELECT 1 FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=$l")) {
            $dk = rows($m, "SELECT store_id, keyword FROM oc_seo_url WHERE query='product_id=$donor' AND language_id=$l");
            if ($dk) {
                $kw = $swap($dk[0]['keyword'], $krep, true); if ($kw === $dk[0]['keyword']) throw new RuntimeException("$pid: size not in the donor keyword");
                if (rows($m, 'SELECT 1 FROM oc_seo_url WHERE keyword=' . e($m, $kw))) throw new RuntimeException("$pid: keyword $kw is taken");
                q($m, 'INSERT INTO oc_seo_url (store_id, language_id, query, keyword) VALUES (' . (int)$dk[0]['store_id'] . ", $l, 'product_id=$pid', " . e($m, $kw) . ')');
                $sid = (int)mysqli_insert_id($m);
            }
        }
        $J[] = array('product_id' => $pid, 'lang' => $l, 'donor' => $donor, 'seo_url_id' => $sid, 'keyword' => $kw, 'name' => oc_plain($new['name']));
        say("$pid ($l from $donor): " . oc_plain($new['name']) . "  |  $kw  |  " . oc_plain($new['meta_description']));
    }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run: ' . count($J) . ' cards would get the missing row'); exit; }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT'); say(count($J) . " cards got the missing row, journal $jf");
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
