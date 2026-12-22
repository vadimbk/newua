<?php
/**
 * Adds the missing RU row (oc_product_description, language 2) and the RU SEO keyword of a HOEGERT card that has only the UK row,
 * copied from a size sibling of the same set with the size replaced (ru_row_add.tsv). lsphp74.
 *   ru_row_add.php add      --config=<config.php> --tsv=<rules> --journal=<file.json> [--dry-run]   (dry run: written and rolled back)
 *   ru_row_add.php rollback --config=<config.php> --journal=<file.json>
 * TSV: product_id, donor product_id, donor size ("XL / 2XL"), card size ("3XL / 4XL"). The dashed form of the size ("XL-2XL")
 * and the lower-case keyword form ("xl-2xl") are replaced too. The price in meta_description is taken from the card's own UK meta.
 * The description stays empty: hoegert_db.php writes it with the attributes and photos. One transaction.
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) {
        q($m, 'DELETE FROM oc_product_description WHERE product_id=' . (int)$r['product_id'] . ' AND language_id=2');
        if ($r['seo_url_id']) q($m, 'DELETE FROM oc_seo_url WHERE seo_url_id=' . (int)$r['seo_url_id'] . ' AND language_id=2');
    }
    q($m, 'COMMIT'); say(count($J) . ' cards rolled back'); exit;
}
if ($o['_cmd'] !== 'add') fail('add | rollback');
$F = array('name', 'tag', 'meta_title', 'meta_description', 'meta_keyword', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title', 'tab_title');
$art = function ($name) { return preg_match('/\(([^()]+)\)\s*$/u', oc_plain($name), $x) ? $x[1] : ''; };
q($m, 'START TRANSACTION'); $J = array();
try {
    foreach (file(need($o, 'tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) {
        if ($l[0] === '#') continue; $x = explode("\t", $l); if (count($x) !== 4) throw new RuntimeException("bad line: $l");
        list($pid, $donor, $from, $to) = array((int)$x[0], (int)$x[1], $x[2], $x[3]);
        $rep = array($from => $to, str_replace(' / ', '-', $from) => str_replace(' / ', '-', $to));
        $krep = array(strtolower(str_replace(' / ', '-', $from)) => strtolower(str_replace(' / ', '-', $to)));
        if (rows($m, "SELECT 1 FROM oc_product_description WHERE product_id=$pid AND language_id=2")) throw new RuntimeException("$pid: RU row exists");
        $uk = rows($m, "SELECT name, meta_description FROM oc_product_description WHERE product_id=$pid AND language_id=3"); if (!$uk) throw new RuntimeException("$pid: no UK row");
        $d = rows($m, "SELECT * FROM oc_product_description WHERE product_id=$donor AND language_id=2"); if (!$d) throw new RuntimeException("$donor: no RU row");
        $d = $d[0]; if (substr_count($d['name'], $from) !== 1) throw new RuntimeException("$donor: '$from' is not once in the name");
        $new = $d; $new['product_id'] = $pid; $new['description'] = '';
        foreach ($F as $f) $new[$f] = strtr($d[$f], $rep);
        if ($art($new['name']) === '' || $art($new['name']) !== $art($uk[0]['name'])) throw new RuntimeException("$pid: article differs: " . $new['name'] . ' / ' . $uk[0]['name']);
        if (strpos($d['meta_description'], ' грн') !== false) {
            if (!preg_match('/за (\d+)\s*грн/u', $uk[0]['meta_description'], $pu)) throw new RuntimeException("$pid: no price in the UK meta");
            $new['meta_description'] = preg_replace('/за \d+ грн/u', 'за ' . $pu[1] . ' грн', $new['meta_description'], -1, $n); if ($n !== 1) throw new RuntimeException("$pid: price not once in the RU meta");
        }
        $cols = array(); $vals = array(); foreach ($new as $k => $v) { $cols[] = "`$k`"; $vals[] = e($m, $v); }
        q($m, 'INSERT INTO oc_product_description (' . implode(', ', $cols) . ') VALUES (' . implode(', ', $vals) . ')');
        $sid = 0; $kw = '';
        if (!rows($m, "SELECT 1 FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=2")) {
            $dk = rows($m, "SELECT store_id, keyword FROM oc_seo_url WHERE query='product_id=$donor' AND language_id=2");
            if ($dk) {
                $kw = strtr($dk[0]['keyword'], $krep); if ($kw === $dk[0]['keyword']) throw new RuntimeException("$pid: size not in the donor keyword");
                if (rows($m, 'SELECT 1 FROM oc_seo_url WHERE keyword=' . e($m, $kw))) throw new RuntimeException("$pid: keyword $kw is taken");
                q($m, 'INSERT INTO oc_seo_url (store_id, language_id, query, keyword) VALUES (' . (int)$dk[0]['store_id'] . ", 2, 'product_id=$pid', " . e($m, $kw) . ')');
                $sid = (int)mysqli_insert_id($m);
            }
        }
        $J[] = array('product_id' => $pid, 'seo_url_id' => $sid, 'keyword' => $kw, 'name' => oc_plain($new['name']));
        say("$pid: " . oc_plain($new['name']) . "  |  $kw  |  " . oc_plain($new['meta_description']));
    }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run: ' . count($J) . ' cards would get a RU row'); exit; }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT'); say(count($J) . " cards got a RU row, journal $jf");
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
