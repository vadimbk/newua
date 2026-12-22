<?php
/**
 * Write Grand Instrument (upc GI-) cards: texts RU+UK, attributes, gallery photos (content.py of scripts/gi_enrich). lsphp74.
 * Copy of scripts/yato_enrich/toya_enrich.php; added: supplier values are folded into the unit attributes of the DB
 * (attr_unit_fold: "Вес" = "2.73 кг" -> "Вес, кг" = "2.73"), and old attributes covered by a supplier row are removed by id (del_ids;
 * the plan keeps their RU/UK names for another DB).
 *   plan     --config=<config.php> --save=<dir>             - read only: content.json -> plan_<db>.json, prints a summary
 *   apply    --config=<config.php> --save=<dir> [--dry-run] - one transaction, stops when a card changed since the plan; journal before_<db>_<time>.json;
 *                                                             --dry-run: everything is written and read back, then rolled back (no journal)
 *   rollback --config=<config.php> --journal=<before.json>  - put texts, attributes and photos back
 * content.json (content.py): pid -> {desc: {2, 3}, attrs: [[RU name, UK name, ru, uk]], del_ids: [attribute id] | del_pairs: [[RU, UK]], main, extra: [path below image/],
 *   fix_rows: [[RU name, UK name, RU value, UK value, new RU, new UK]]} - a row written earlier (own attribute or an item of
 *   "Дополнительные характеристики") with exactly that value is deleted (new values empty) or gets the new values (a selling tail cut).
 * Attributes go by the RU+UK name pair, so ls and prod may differ in ids. Names, meta, prices, URLs and categories are never touched.
 * New products (new.php -> content.json "create"): plan checks that the product_id, sku, upc and SEO keywords are free on this DB, the
 * category is enabled and the manufacturer exists once; apply inserts the product (copy of the 2026-11 gi_import_new.php conventions:
 * stock_status 5, subtract 0, store 0, layout 0, one category, default_meta 0) with its content in the same transaction; the journal
 * marks it "created", rollback deletes it with its SEO URLs.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
require_once __DIR__ . '/../lib/attr_units.php';
/** attributes of every group by name pair, the most used first */
function index_all($m) {
    $i = array();
    foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk, COALESCE(c.n,0) used FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3
                       LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=r.attribute_id WHERE r.language_id=2 ORDER BY used DESC, id") as $r) { $k = attr_pair_key($r['ru'], $r['uk']); if (!isset($i[$k])) $i[$k] = (int)$r['id']; }
    return $i;
}
const PRODUCT_TABLES = array('oc_product_attribute', 'oc_product_special', 'oc_product_discount', 'oc_product_image', 'oc_product_to_layout',
                            'oc_product_to_store', 'oc_product_to_category', 'oc_product_description', 'oc_product');
/** what a new product needs on this DB, or an error text */
function create_check($m, $pid, $c) {
    if (rows($m, "SELECT 1 FROM oc_product WHERE product_id=$pid")) return 'product_id taken';
    if (rows($m, "SELECT 1 FROM oc_product WHERE sku=" . e($m, $c['sku']))) return "sku $c[sku] taken";
    if (rows($m, "SELECT product_id FROM oc_product WHERE FIND_IN_SET(" . e($m, mb_strtolower($c['upc'])) . ", LOWER(REPLACE(upc, ' ', '')))")) return "$c[upc] already on a card";
    foreach (array_unique($c['keyword']) as $k) if (rows($m, "SELECT 1 FROM oc_seo_url WHERE keyword=" . e($m, $k))) return "SEO keyword $k taken";
    if (!rows($m, "SELECT 1 FROM oc_category WHERE status=1 AND category_id=" . (int)$c['category_id'])) return "category $c[category_id] missing or disabled";
    $mf = rows($m, "SELECT manufacturer_id FROM oc_manufacturer WHERE name=" . e($m, $c['manufacturer']));
    if (count($mf) !== 1) return "manufacturer $c[manufacturer]: " . count($mf) . ' rows';
    return (int)$mf[0]['manufacturer_id'];
}
function create_product($m, $pid, $c, $mid, $desc) {
    q($m, "INSERT INTO oc_product SET product_id=$pid, model='', sku=" . e($m, $c['sku']) . ", upc=" . e($m, $c['upc']) . ", ean='', jan='', isbn='', mpn='', location='',
        quantity=" . (int)$c['quantity'] . ", stock_status_id=5, image='', manufacturer_id=$mid, shipping=1, price=" . sprintf('%.4F', $c['price']) . ",
        cost_price=" . sprintf('%.4F', $c['cost_price']) . ", points=0, tax_class_id=0, date_available=CURDATE(), weight=0, weight_class_id=1, length=0, width=0,
        height=0, length_class_id=1, subtract=0, minimum=1, sort_order=0, status=1, date_added=NOW(), date_modified=NOW(), unixml_feed='', unixml_link='', viewed=0, oct_stickers=''");
    foreach (array(2, 3) as $l) {
        q($m, "INSERT INTO oc_product_description SET product_id=$pid, language_id=$l, name=" . e($m, oc($c['name'][$l])) . ", featured='', fimage='', video1='',
            html_slick_listing='', html_product_right='', html_product_tab='', tab_title='', description=" . e($m, oc($desc[$l])) . ", tag='',
            meta_title=" . e($m, oc($c['meta_title'][$l])) . ", meta_description=" . e($m, oc($c['meta_description'][$l])) . ", meta_keyword='', custom_alt='',
            custom_h1='', custom_h2='', custom_imgtitle='', custom_title='', default_meta=0");
        q($m, "INSERT INTO oc_seo_url SET store_id=0, language_id=$l, query='product_id=$pid', keyword=" . e($m, $c['keyword'][$l]));
    }
    q($m, "INSERT INTO oc_product_to_category SET product_id=$pid, category_id=" . (int)$c['category_id']);
    q($m, "INSERT INTO oc_product_to_store SET product_id=$pid, store_id=0");
    q($m, "INSERT INTO oc_product_to_layout SET product_id=$pid, store_id=0, layout_id=0");
}
function card_state($m, $pid) {
    $s = array('image' => rows($m, "SELECT image FROM oc_product WHERE product_id=$pid")[0]['image'], 'desc' => array());
    foreach (rows($m, "SELECT language_id, description FROM oc_product_description WHERE product_id=$pid ORDER BY language_id") as $r) $s['desc'][$r['language_id']] = $r['description'];
    $s['attrs'] = rows($m, "SELECT attribute_id, language_id, text FROM oc_product_attribute WHERE product_id=$pid ORDER BY attribute_id, language_id");
    $s['images'] = rows($m, "SELECT product_image_id, image, sort_order FROM oc_product_image WHERE product_id=$pid ORDER BY product_image_id");
    return $s;
}
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $m = db_connect(need($o, 'config'), $cmd === 'plan'); $img = dirname(need($o, 'config')) . '/image/';
if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal');
    q($m, 'START TRANSACTION');
    foreach ($J as $pid => $s) { $pid = (int)$pid;
        if (!empty($s['created'])) { foreach (PRODUCT_TABLES as $t) q($m, "DELETE FROM $t WHERE product_id=$pid"); q($m, "DELETE FROM oc_seo_url WHERE query='product_id=$pid'"); continue; }
        q($m, "UPDATE oc_product SET image=" . e($m, $s['image']) . " WHERE product_id=$pid");
        foreach ($s['desc'] as $l => $d) q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid"); q($m, "DELETE FROM oc_product_image WHERE product_id=$pid");
        foreach ($s['attrs'] as $a) q($m, "INSERT INTO oc_product_attribute SET product_id=$pid, attribute_id=" . (int)$a['attribute_id'] . ", language_id=" . (int)$a['language_id'] . ", text=" . e($m, $a['text']));
        foreach ($s['images'] as $a) q($m, "INSERT INTO oc_product_image SET product_image_id=" . (int)$a['product_image_id'] . ", product_id=$pid, image=" . e($m, $a['image']) . ", sort_order=" . (int)$a['sort_order']);
    }
    q($m, 'COMMIT'); say(count($J) . ' cards rolled back'); exit;
}
$dir = need($o, 'save');
if ($cmd === 'plan') {
    $IN = json_decode(file_get_contents("$dir/content.json"), true); if (!$IN) fail('no content.json');
    $ix = index_all($m); $SIB = attr_unit_siblings($m); $P = array(); $new = array();
    $CAT = array(); foreach (rows($m, "SELECT pc.product_id pid, MIN(cd.name) n FROM oc_product_to_category pc JOIN oc_category_description cd ON cd.category_id=pc.category_id AND cd.language_id=2 GROUP BY pc.product_id") as $r) $CAT[(int)$r['pid']] = oc_plain($r['n']);
    $ANAME = array(); foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2") as $r) $ANAME[(int)$r['id']] = array(oc_plain($r['ru']), oc_plain($r['uk'])); $n = array('cards' => 0, 'texts' => 0, 'attrs add' => 0, 'attrs change' => 0, 'attrs same' => 0, 'del' => 0, 'main' => 0, 'extra' => 0);
    // pass 1: fold every card, count the cards of each attribute name the DB does not have yet
    $FOLD = array(); $CNT = array();
    foreach ($IN as $pid => $c) { $pid = (int)$pid; $fold = array(); $seen = array();
        if (!empty($c['create'])) $CAT[$pid] = oc_plain($c['create']['category'][2]);
        foreach ($c['attrs'] as $a) { $f = attr_unit_fold(array('name_ru' => $a[0], 'name_uk' => $a[1], 'text_ru' => $a[2], 'text_uk' => $a[3]), $SIB, isset($CAT[$pid]) ? $CAT[$pid] : null);
            $a = array(attr_clean_name($f['name_ru']), attr_clean_name($f['name_uk']), attr_clean_value($f['text_ru']), attr_clean_value($f['text_uk'])); $fold[] = $a;
            $k = attr_pair_key($a[0], $a[1]); if (!isset($ix[$k]) && !isset($seen[$k])) { $seen[$k] = 1; $CNT[$k] = (isset($CNT[$k]) ? $CNT[$k] : 0) + 1; } }
        $FOLD[$pid] = $fold; }
    // a new name only when it lands on 3+ cards (Vadym 2026-12-20, YATO / UNI-T rule); rarer rows go to "Дополнительные характеристики" (664)
    $XK = attr_pair_key('Дополнительные характеристики', 'Додаткові характеристики'); $n['rare to 664'] = 0;
    $n['create'] = 0; $n['fix'] = 0; $n['fix not found'] = 0;
    foreach ($IN as $pid => $c) { $pid = (int)$pid; $mk = 0;
        if (!empty($c['create'])) { $mk = create_check($m, $pid, $c['create']); if (!is_int($mk)) { say("$pid {$c['create']['upc']}: not created: $mk"); continue; }
            $s = array('image' => '', 'desc' => array(), 'attrs' => array(), 'images' => array()); $n['create']++; }
        else { $s = card_state($m, $pid); if (count($s['desc']) < 2) fail("$pid: no text rows"); }
        $cur = array(); foreach ($s['attrs'] as $r) $cur[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
        $p = array('before' => $s, 'desc' => array(), 'attrs' => array(), 'del' => array(), 'main' => '', 'extra' => array()); $used = array();
        if ($mk) $p['create'] = $c['create'] + array('manufacturer_id' => $mk);
        // old duplicates by id (same DB) or by RU/UK name pair (another DB: ids differ between ls and prod)
        $DEL = array_map('intval', isset($c['del_ids']) ? $c['del_ids'] : array());
        if (!empty($c['del_pairs'])) foreach ($c['del_pairs'] as $dp) { $dk = attr_pair_key($dp[0], $dp[1]); if (isset($ix[$dk])) $DEL[] = $ix[$dk]; }
        // rows written earlier that must go or be cut (fix_rows): matched by name pair and current value
        $XID = $ix[$XK]; $x664 = isset($cur[$XID][2], $cur[$XID][3]) ? array($cur[$XID][2], $cur[$XID][3]) : null; $x664_0 = $x664; $FIXA = array();
        $sp = function ($t) { return $t === '' ? array() : array_map('trim', explode('; ', $t)); };
        foreach (isset($c['fix_rows']) ? $c['fix_rows'] : array() as $f) { $k = attr_pair_key($f[0], $f[1]); $id = isset($ix[$k]) ? $ix[$k] : 0;
            if ($id && isset($cur[$id][2]) && in_array($cur[$id][2], array($f[2], attr_clean_value($f[2])), true)) {
                if ($f[4] === '') $DEL[] = $id; else $FIXA[] = array('aid' => $id, 'key' => $k, 'name' => $f[0], 'ru' => attr_clean_value($f[4]), 'uk' => attr_clean_value($f[5]));
                $n['fix']++; continue; }
            if ($x664) { $ru = $sp($x664[0]); $uk = $sp($x664[1]); $i = array_search("$f[0]: $f[2]", $ru, true); $j = array_search("$f[1]: $f[3]", $uk, true);
                if ($i !== false && $j !== false) {
                    if ($f[4] === '') { unset($ru[$i], $uk[$j]); } else { $ru[$i] = "$f[0]: $f[4]"; $uk[$j] = "$f[1]: $f[5]"; }
                    $x664 = array(implode('; ', $ru), implode('; ', $uk)); $n['fix']++; continue; } }
            say("$pid: fix row not found: $f[0] = $f[2]"); $n['fix not found']++; }
        $fold = array(); $rare = array(array(), array());
        foreach ($FOLD[$pid] as $a) { $k = attr_pair_key($a[0], $a[1]);
            $in664 = $x664 && in_array("$a[0]: $a[2]", $sp($x664[0]), true);   // already an item there: stays (no copy as its own row)
            if ($in664 || (!isset($ix[$k]) && $CNT[$k] < 3 && !attr_mains_id($m, $pid, $a[0], $a[2], 0))) { $rare[0][] = "$a[0]: $a[2]"; $rare[1][] = "$a[1]: $a[3]"; $n['rare to 664']++; continue; }
            $fold[] = $a; }
        if ($rare[0]) { $xid = $ix[$XK];   // an old value marked for deletion (a dump of rows the supplier repeats) is not kept
            $old = $x664 && !in_array($xid, $DEL, true) ? $x664 : array('', '');
            $add = array(array(), array()); foreach ($rare[0] as $i => $x) if (strpos($old[0], $x) === false) { $add[0][] = $x; $add[1][] = $rare[1][$i]; }   // a second run adds nothing
            if ($add[0]) $fold[] = array('Дополнительные характеристики', 'Додаткові характеристики', implode('; ', array_filter(array_merge(array($old[0]), $add[0]), 'strlen')), implode('; ', array_filter(array_merge(array($old[1]), $add[1]), 'strlen'))); }
        $has664 = false; foreach ($fold as $a) if (attr_pair_key($a[0], $a[1]) === $XK) $has664 = true;
        if ($x664 !== $x664_0 && !$has664) {       // only fix_rows changed "Дополнительные характеристики": write the rest or delete the row
            if ($x664[0] === '' || $x664[1] === '') $DEL[] = $XID; else $fold[] = array('Дополнительные характеристики', 'Додаткові характеристики', $x664[0], $x664[1]); }
        $tgt = array();   // every attribute id the card keeps or writes, "same" rows included: never deleted as an old duplicate
        foreach ($fold as $a) { $k = attr_pair_key($a[0], $a[1]); $tid = attr_mains_id($m, $pid, $a[0], $a[2], isset($ix[$k]) ? $ix[$k] : 0); if ($tid) $tgt[$tid] = 1; }
        foreach ($fold as $a) { $k = attr_pair_key($a[0], $a[1]); $id = attr_mains_id($m, $pid, $a[0], $a[2], isset($ix[$k]) ? $ix[$k] : 0); if (!$id) $new[$k] = array($a[0], $a[1]);
            if (isset($used[$k])) { say("$pid: $a[0] twice, the first row stays"); continue; } $used[$k] = 1; if (trim($a[2]) === '' || trim($a[3]) === '') fail("$pid: $a[0] empty");
            if ($id && isset($cur[$id][2], $cur[$id][3]) && $cur[$id][2] === $a[2] && $cur[$id][3] === $a[3]) { $n['attrs same']++; continue; }
            $n[$id && isset($cur[$id]) ? 'attrs change' : 'attrs add']++; $p['attrs'][] = array('aid' => $id, 'key' => $k, 'name' => $a[0], 'ru' => $a[2], 'uk' => $a[3]); }
        foreach ($FIXA as $a) { if (isset($used[$a['key']])) continue; $used[$a['key']] = 1; $p['attrs'][] = $a; $n['attrs change']++; }
        $p['del_names'] = array();
        foreach (array_unique($DEL) as $id) { $id = (int)$id; $mine = isset($tgt[$id]);
            if (isset($cur[$id]) && !$mine) { $p['del'][] = $id; $p['del_names'][] = isset($ANAME[$id]) ? $ANAME[$id] : array('', ''); $n['del']++; } }
        foreach (array(2, 3) as $l) if (isset($c['desc'][$l]) && (!isset($s['desc'][$l]) || oc_plain($s['desc'][$l]) !== oc_plain($c['desc'][$l]))) $p['desc'][$l] = oc_plain($c['desc'][$l]);
        if ($mk && count($p['desc']) < 2) fail("$pid: a new product needs both texts");
        $have = $c['main'] !== '' && $c['main'] !== $s['image'] ? array() : array($s['image']); foreach ($s['images'] as $r) $have[] = $r['image'];
        if ($c['main'] !== '' && $c['main'] !== $s['image']) $p['main'] = $c['main'];
        foreach ($c['extra'] as $x) if (!in_array($x, $have, true) && $x !== $c['main']) $p['extra'][] = $x;
        foreach (array_filter(array_merge(array($p['main']), $p['extra'])) as $x) if (!is_file($img . $x)) fail("$pid: no file $x");
        $n['texts'] += count($p['desc']); $n['main'] += $p['main'] !== ''; $n['extra'] += count($p['extra']);
        if ($mk || $p['desc'] || $p['attrs'] || $p['del'] || $p['main'] || $p['extra']) { $P[$pid] = $p; $n['cards']++; }
    }
    file_put_contents("$dir/plan_{$m->db_name}.json", json_encode(array('db' => $m->db_name, 'new' => $new, 'cards' => $P), JSON_UNESCAPED_UNICODE));
    say($m->db_name . ' ' . json_encode($n) . ', new attributes ' . count($new)); foreach ($new as $a) say("  $a[0] / $a[1]"); exit;
}
if ($cmd !== 'apply') fail('plan | apply | rollback');
$PL = json_decode(file_get_contents("$dir/plan_{$m->db_name}.json"), true); if (!$PL || $PL['db'] !== $m->db_name) fail('no plan for this DB');
q($m, 'START TRANSACTION');
try {
    $before = array();
    foreach ($PL['cards'] as $pid => $c) {
        if (!empty($c['create'])) { $x = create_check($m, (int)$pid, $c['create']); if ($x !== (int)$c['create']['manufacturer_id']) throw new RuntimeException("new $pid: " . (is_int($x) ? 'manufacturer id changed' : $x)); $before[$pid] = array('created' => 1); continue; }
        $s = card_state($m, (int)$pid); if ($s != $c['before']) throw new RuntimeException("card $pid changed after the plan"); $before[$pid] = $s; }
    $jf = "$dir/before_{$m->db_name}_" . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($before, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    $new = array(); foreach ($PL['new'] as $k => $a) $new[$k] = attr_create($m, $a[0], $a[1]); $n = 0;
    foreach ($PL['cards'] as $pid => $c) { $pid = (int)$pid;
        if (!empty($c['create'])) { create_product($m, $pid, $c['create'], (int)$c['create']['manufacturer_id'], $c['desc']); $c['desc'] = array(); }
        foreach ($c['desc'] as $l => $h) q($m, "UPDATE oc_product_description SET description=" . e($m, oc($h)) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        foreach ($c['del'] as $a) q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=" . (int)$a);
        foreach ($c['attrs'] as $a) { $aid = $a['aid'] ?: $new[$a['key']]; q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid AND language_id IN (2,3)"); attr_write_row($m, $pid, $aid, $a['ru'], $a['uk']); $n++; }
        $so = 0; foreach ($c['before']['images'] as $r) $so = max($so, (int)$r['sort_order']);
        if ($c['main'] !== '') q($m, "UPDATE oc_product SET image=" . e($m, $c['main']) . " WHERE product_id=$pid");
        foreach ($c['extra'] as $x) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, $x) . ", sort_order=" . (++$so));
    }
    foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); $have = array(); foreach ($s['attrs'] as $r) $have[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']); // read everything back
        foreach ($c['desc'] as $l => $h) if (oc_plain($s['desc'][$l]) !== oc_plain($h)) throw new RuntimeException("$pid: text $l differs after the write");
        foreach ($c['attrs'] as $a) { $aid = $a['aid'] ?: $new[$a['key']]; if (!isset($have[$aid][2], $have[$aid][3]) || $have[$aid][2] !== $a['ru'] || $have[$aid][3] !== $a['uk']) throw new RuntimeException("$pid: $a[name] differs after the write"); }
        if (count($s['images']) !== count($c['before']['images']) + count($c['extra'])) throw new RuntimeException("$pid: photo rows"); }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); unlink($jf); say($m->db_name . ': dry run, ' . count($PL['cards']) . " cards written, read back and rolled back, $n attribute rows"); exit; }
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say($m->db_name . ': ' . count($PL['cards']) . ' cards (' . count(array_filter($PL['cards'], function ($c) { return !empty($c['create']); })) . " created), $n attribute rows, " . count($new) . " new attributes, journal $jf");
