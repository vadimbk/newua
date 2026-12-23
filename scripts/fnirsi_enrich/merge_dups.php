<?php
/**
 * Two FNIRSI cards for one product with the same supplier codes (Vadym 2026-12-23 "Неправильно, что по 2 товара имеют одинаковый
 * артикул" -> "сделай, как правильно"): the card with stock and more orders stays, the other one is merged into it:
 * its upc is emptied (the import updates one card), status=0, its SEO keywords leave oc_seo_url and become 301 redirects
 * (oc_seo_url_generator_redirects, query = the kept card) and its old redirect rows are pointed to the kept card;
 * blog-article and wishlist links move to the kept card (dropped where the kept card is already there). lsphp74.
 *   merge_dups.php <config.php> <journal dir> [apply]      rollback: merge_dups.php <config.php> --rollback=<journal>
 */
$PAIRS = array(902763 => 904215, 7806785 => 7805927);   // duplicate => kept: FNIRSI-150, DST-201
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$all = function ($sql) use ($m) { $r = $m->query($sql); if (!$r) throw new RuntimeException($m->error . " in $sql"); return $r === true ? array() : $r->fetch_all(MYSQLI_ASSOC); };
$e = function ($s) use ($m) { return "'" . $m->real_escape_string($s) . "'"; };
$LINKS = array('oc_oct_blogarticle_related_product' => 'blogarticle_id', 'oc_customer_wishlist' => 'customer_id');

if (isset($argv[2]) && strpos($argv[2], '--rollback=') === 0) {
    $J = json_decode(file_get_contents(substr($argv[2], 11)), true); if (!$J) exit("bad journal\n");
    $m->begin_transaction();
    try {
        foreach ($J as $d => $x) {
            $all("UPDATE oc_product SET upc=" . $e($x['product']['upc']) . ", status=" . (int)$x['product']['status'] . " WHERE product_id=" . (int)$d);
            foreach ($x['seo'] as $r) $all("INSERT INTO oc_seo_url SET seo_url_id=" . (int)$r['seo_url_id'] . ", store_id=" . (int)$r['store_id'] . ", language_id=" . (int)$r['language_id'] . ", query=" . $e($r['query']) . ", keyword=" . $e($r['keyword']));
            if ($x['redir_new']) $all('DELETE FROM oc_seo_url_generator_redirects WHERE seo_url_id IN (' . implode(',', array_map('intval', $x['redir_new'])) . ')');
            foreach ($x['redir_old'] as $r) $all("UPDATE oc_seo_url_generator_redirects SET query=" . $e($r['query']) . ", seo_url_actual=" . $e($r['seo_url_actual']) . " WHERE seo_url_id=" . (int)$r['seo_url_id']);
            foreach ($x['links'] as $t => $rows) foreach ($rows as $r) {
                $all("DELETE FROM $t WHERE {$LINKS[$t]}=" . (int)$r[$LINKS[$t]] . " AND product_id=" . (int)$x['keep'] . " AND " . ($r['_moved'] ? '1' : '0'));
                unset($r['_moved']); $all("INSERT IGNORE INTO $t SET " . implode(', ', array_map(function ($k, $v) use ($e) { return "`$k`=" . ($v === null ? 'NULL' : $e($v)); }, array_keys($r), $r)));
            }
        }
        $m->commit(); exit("rolled back\n");
    } catch (Throwable $x) { $m->rollback(); exit('rollback failed: ' . $x->getMessage() . "\n"); }
}

$go = isset($argv[3]) && $argv[3] === 'apply'; $J = array();
foreach ($PAIRS as $d => $k) {
    $p = $all("SELECT product_id, upc, status, quantity FROM oc_product WHERE product_id IN ($d,$k) ORDER BY product_id=$k");
    if (count($p) != 2 || !$p[1]['status']) exit("$d/$k: cards missing or the kept one is disabled, stop\n");
    $kk = array(); foreach ($all("SELECT language_id, keyword FROM oc_seo_url WHERE store_id=0 AND query='product_id=$k'") as $r) $kk[$r['language_id']] = $r['keyword'];
    $J[$d] = array('keep' => $k, 'product' => $p[0], 'kept_keywords' => $kk,
        'seo' => $all("SELECT * FROM oc_seo_url WHERE query='product_id=$d'"),
        'redir_old' => $all("SELECT seo_url_id, language_id, query, seo_url_old, seo_url_actual FROM oc_seo_url_generator_redirects WHERE query='product_id=$d'"),
        'redir_new' => array(), 'links' => array());
    foreach ($LINKS as $t => $c) $J[$d]['links'][$t] = $all("SELECT * FROM $t WHERE product_id=$d");
    foreach ($J[$d]['seo'] as $r) if (!isset($kk[$r['language_id']])) exit("$k has no keyword for language {$r['language_id']}, stop\n");
    echo "$d -> $k: upc '{$p[0]['upc']}' -> '', status 0, ", count($J[$d]['seo']), " keywords -> 301, ", count($J[$d]['redir_old']), " old redirects moved, links ",
        json_encode(array_map('count', $J[$d]['links'])), "\n";
    foreach ($J[$d]['seo'] as $r) echo "   L{$r['language_id']} {$r['keyword']} -> {$kk[$r['language_id']]}\n";
}
if (!$go) exit("dry run\n");
$jf = "$argv[2]/merge_dups_" . DB_DATABASE . '_' . date('Ymd_His') . '.json';
if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) exit("journal not written\n");
$m->begin_transaction();
try {
    foreach ($J as $d => &$x) {
        $k = $x['keep'];
        $all("UPDATE oc_product SET upc='', status=0 WHERE product_id=$d");
        foreach ($x['seo'] as $r) {
            $all("DELETE FROM oc_seo_url WHERE seo_url_id=" . (int)$r['seo_url_id']);
            $all("INSERT INTO oc_seo_url_generator_redirects SET store_id=" . (int)$r['store_id'] . ", language_id=" . (int)$r['language_id'] . ", seo_url_old=" . $e($r['keyword'])
                . ", seo_url_actual=" . $e($x['kept_keywords'][$r['language_id']]) . ", query='product_id=$k'");
            $x['redir_new'][] = $m->insert_id;
        }
        foreach ($x['redir_old'] as $r) $all("UPDATE oc_seo_url_generator_redirects SET query='product_id=$k', seo_url_actual=" . $e($x['kept_keywords'][$r['language_id']]) . " WHERE seo_url_id=" . (int)$r['seo_url_id']);
        foreach ($x['links'] as $t => &$rows) foreach ($rows as &$r) {
            $c = $LINKS[$t]; $has = $all("SELECT 1 FROM $t WHERE $c=" . (int)$r[$c] . " AND product_id=$k");
            $r['_moved'] = !$has;
            if ($has) $all("DELETE FROM $t WHERE $c=" . (int)$r[$c] . " AND product_id=$d"); else $all("UPDATE $t SET product_id=$k WHERE $c=" . (int)$r[$c] . " AND product_id=$d");
        }
        unset($rows, $r);
        // read back
        $p = $all("SELECT upc, status FROM oc_product WHERE product_id=$d")[0];
        if ($p['upc'] !== '' || $p['status'] != 0 || $all("SELECT 1 FROM oc_seo_url WHERE query='product_id=$d'")
            || count($all("SELECT 1 FROM oc_seo_url_generator_redirects WHERE query='product_id=$d'"))) throw new RuntimeException("$d: read back differs");
    }
    unset($x);
    if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    $m->commit();
} catch (Throwable $x) { $m->rollback(); exit('rolled back: ' . $x->getMessage() . "\n"); }
echo "merged ", count($J), " cards, journal $jf\n";
