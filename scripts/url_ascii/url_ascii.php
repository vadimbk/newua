<?php
/**
 * Product SEO keywords with non-ASCII characters -> ASCII, the old keyword goes to the redirects table of SEO URL Generator
 * (oc_seo_url_generator_redirects: startup/seo_url.php answers an unknown old keyword with a 301 to the actual one). lsphp74.
 * The keywords of 2023-11 .. 2025-05 imports hold Cyrillic letters in UK keywords ("klіschі") and signs ("40°c", "145×223").
 * Only those characters change, by the site's own Ukrainian transliteration (і -> i, ї -> yi, є -> ye, ґ -> g); the rest stays.
 *   url_ascii.php plan     --config=<config.php> --out=<plan.json> (--ids=<pid,..> | --manufacturer=<id> [--limit=N] | --all)
 *   url_ascii.php apply    --config=<config.php> --plan=<plan.json> --journal=<before.json>   (stops when a keyword changed since the plan)
 *   url_ascii.php rollback --config=<config.php> --journal=<before.json>
 * Products only (category URLs are never touched). A new keyword taken by another row gets -2, -3. Redirect rows that point to an
 * old keyword are moved to the new one (no double hop). One transaction, everything read back before COMMIT.
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
$MAP = array('і' => 'i', 'І' => 'i', 'ї' => 'yi', 'Ї' => 'yi', 'є' => 'ye', 'Є' => 'ye', 'ґ' => 'g', 'Ґ' => 'g', '×' => 'x', '°' => '', '²' => '2', '³' => '3',
    '¼' => '1-4', '½' => '1-2', '¾' => '3-4', "\u{2013}" => '-', "\u{2014}" => '-', "\u{a0}" => '-', "\u{201d}" => '', "\u{201c}" => '', "\u{201e}" => '',
    "\u{2019}" => '', 'ø' => '', "\u{2300}" => '', 'ω' => 'om', 'μ' => 'mk', 'ë' => 'e', 'Ω' => 'om', '~' => '-');
function ascii_kw($k, $MAP) {
    $n = strtr($k, $MAP);
    $n = preg_replace('/[^\x00-\x7f]/u', '', $n);          // anything left that has no rule
    $n = preg_replace('/-{2,}/', '-', $n); return trim($n, '-');
}
$cmd = $o['_cmd'];
if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal');
    q($m, 'START TRANSACTION');
    foreach ($J['seo'] as $r) q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, $r['old']) . ' WHERE seo_url_id=' . (int)$r['seo_url_id']);
    foreach ($J['redir_new'] as $id) q($m, 'DELETE FROM oc_seo_url_generator_redirects WHERE seo_url_id=' . (int)$id);
    foreach ($J['redir_moved'] as $r) q($m, 'UPDATE oc_seo_url_generator_redirects SET seo_url_actual=' . e($m, $r['old']) . ' WHERE seo_url_id=' . (int)$r['id']);
    q($m, 'COMMIT'); say(count($J['seo']) . ' keywords rolled back'); exit;
}
if ($cmd === 'plan') {
    $w = "s.store_id=0 AND s.query LIKE 'product_id=%' AND s.keyword REGEXP '[^ -~]'";
    if (isset($o['ids'])) $w .= ' AND s.query IN (' . implode(',', array_map(function ($i) use ($m) { return e($m, 'product_id=' . (int)$i); }, explode(',', $o['ids']))) . ')';
    elseif (isset($o['manufacturer'])) $w .= ' AND p.manufacturer_id=' . (int)$o['manufacturer'];
    elseif (!isset($o['all'])) fail('--ids, --manufacturer or --all');
    $pids = array_map(function ($r) { return (int)$r['product_id']; }, rows($m, "SELECT DISTINCT p.product_id FROM oc_seo_url s JOIN oc_product p ON s.query=CONCAT('product_id=',p.product_id) WHERE $w ORDER BY p.product_id" . (isset($o['limit']) ? ' LIMIT ' . (int)$o['limit'] : '')));
    if (!$pids) fail('nothing to do');
    $rows = rows($m, "SELECT s.seo_url_id, s.language_id, s.keyword, s.query FROM oc_seo_url s WHERE s.store_id=0 AND s.keyword REGEXP '[^ -~]' AND s.query IN (" . implode(',', array_map(function ($p) { return "'product_id=$p'"; }, $pids)) . ')');
    // a keyword is free when only rows of the same product hold it (RU and UK of one card may share one, 1341 cards do)
    $taken = array(); foreach (rows($m, 'SELECT keyword, seo_url_id, query, language_id FROM oc_seo_url WHERE store_id=0') as $r) $taken[mb_strtolower($r['keyword'])][] = $r;
    $busy = function ($k, $r) use (&$taken, &$used) {
        foreach (isset($taken[$k]) ? $taken[$k] : array() as $t) if ((int)$t['seo_url_id'] !== (int)$r['seo_url_id'] && ($t['query'] !== $r['query'] || (int)$t['language_id'] === (int)$r['language_id'])) return true;
        foreach (isset($used[$k]) ? $used[$k] : array() as $u) if ($u['query'] !== $r['query'] || $u['language_id'] === (int)$r['language_id']) return true;
        return false;
    };
    $P = array(); $used = array(); $suf = 0;
    foreach ($rows as $r) {
        $base = ascii_kw($r['keyword'], $MAP); if ($base === '') fail("{$r['seo_url_id']}: empty keyword from {$r['keyword']}");
        $new = $base; $i = 1;
        while ($busy($new, $r)) $new = $base . '-' . (++$i);
        if ($new !== $base) $suf++;
        $used[$new][] = array('query' => $r['query'], 'language_id' => (int)$r['language_id']);
        $P[] = array('seo_url_id' => (int)$r['seo_url_id'], 'language_id' => (int)$r['language_id'], 'query' => $r['query'], 'old' => $r['keyword'], 'new' => $new);
    }
    file_put_contents(need($o, 'out'), json_encode(array('db' => $m->db_name, 'rows' => $P), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
    say(count($pids) . ' products, ' . count($P) . " keywords, $suf with a -N suffix");
    foreach (array_slice($P, 0, 5) as $r) say("  {$r['old']} -> {$r['new']}"); exit;
}
if ($cmd === 'unshare') {
    // a new keyword shared with the other language of the same card works when opened directly, but the redirect from the old
    // keyword then lands on the other language (/uk/<old> -> /<shared>): such rows get -2 like the importer gives (2026-12-23)
    $PL = json_decode(file_get_contents(need($o, 'plan')), true); if (!$PL || $PL['db'] !== $m->db_name) fail('no plan for this DB');
    q($m, 'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED'); q($m, 'START TRANSACTION');
    try {
        $J = array('seo' => array(), 'redir_new' => array(), 'redir_moved' => array());
        foreach ($PL['rows'] as $r) {
            $cur = rows($m, 'SELECT keyword FROM oc_seo_url WHERE seo_url_id=' . (int)$r['seo_url_id'] . ' FOR UPDATE');
            if (!$cur || $cur[0]['keyword'] !== $r['new']) continue;
            if (!rows($m, 'SELECT 1 FROM oc_seo_url WHERE store_id=0 AND keyword=' . e($m, $r['new']) . ' AND seo_url_id<>' . (int)$r['seo_url_id'])) continue;
            $i = 1; do { $k = $r['new'] . '-' . (++$i); } while (rows($m, 'SELECT 1 FROM oc_seo_url WHERE store_id=0 AND keyword=' . e($m, $k)));
            foreach (rows($m, 'SELECT seo_url_id FROM oc_seo_url_generator_redirects WHERE store_id=0 AND language_id=' . (int)$r['language_id'] . ' AND query=' . e($m, $r['query']) . ' AND seo_url_actual=' . e($m, $r['new'])) as $x) $J['redir_moved'][] = array('id' => (int)$x['seo_url_id'], 'old' => $r['new']);
            q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, $k) . ' WHERE seo_url_id=' . (int)$r['seo_url_id']);
            q($m, 'UPDATE oc_seo_url_generator_redirects SET seo_url_actual=' . e($m, $k) . ' WHERE store_id=0 AND language_id=' . (int)$r['language_id'] . ' AND query=' . e($m, $r['query']) . ' AND seo_url_actual=' . e($m, $r['new']));
            $J['seo'][] = array('seo_url_id' => $r['seo_url_id'], 'old' => $r['new'], 'new' => $k);
        }
        if (!file_put_contents(need($o, 'journal'), json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
        q($m, 'COMMIT');
    } catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
    say($m->db_name . ': ' . count($J['seo']) . ' keywords unshared, ' . count($J['redir_moved']) . ' redirect rows moved'); exit;
}
if ($cmd !== 'apply') fail('plan | apply | unshare | rollback');
$PL = json_decode(file_get_contents(need($o, 'plan')), true); if (!$PL || $PL['db'] !== $m->db_name) fail('no plan for this DB');
q($m, 'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED'); q($m, 'START TRANSACTION');
try {
    $J = array('seo' => array(), 'redir_new' => array(), 'redir_moved' => array());
    foreach ($PL['rows'] as $r) {
        $cur = rows($m, 'SELECT keyword FROM oc_seo_url WHERE seo_url_id=' . (int)$r['seo_url_id'] . ' FOR UPDATE');
        if (!$cur || $cur[0]['keyword'] !== $r['old']) throw new RuntimeException("{$r['seo_url_id']} changed since the plan");
        if (rows($m, 'SELECT 1 FROM oc_seo_url WHERE store_id=0 AND keyword=' . e($m, $r['new']) . ' AND seo_url_id<>' . (int)$r['seo_url_id'] . ' AND (query<>' . e($m, $r['query']) . ' OR language_id=' . (int)$r['language_id'] . ')')) throw new RuntimeException("{$r['new']} is taken now");
        $J['seo'][] = array('seo_url_id' => $r['seo_url_id'], 'old' => $r['old'], 'new' => $r['new']);
        foreach (rows($m, 'SELECT seo_url_id FROM oc_seo_url_generator_redirects WHERE store_id=0 AND language_id=' . (int)$r['language_id'] . ' AND seo_url_actual=' . e($m, $r['old'])) as $x) $J['redir_moved'][] = array('id' => (int)$x['seo_url_id'], 'old' => $r['old']);
    }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    foreach ($PL['rows'] as $r) {
        q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, $r['new']) . ' WHERE seo_url_id=' . (int)$r['seo_url_id']);
        q($m, 'UPDATE oc_seo_url_generator_redirects SET seo_url_actual=' . e($m, $r['new']) . ' WHERE store_id=0 AND language_id=' . (int)$r['language_id'] . ' AND seo_url_actual=' . e($m, $r['old']));
        q($m, 'INSERT INTO oc_seo_url_generator_redirects SET store_id=0, language_id=' . (int)$r['language_id'] . ', seo_url_old=' . e($m, $r['old']) . ', seo_url_actual=' . e($m, $r['new']) . ', query=' . e($m, $r['query']));
        $J['redir_new'][] = (int)$m->insert_id;
    }
    foreach ($PL['rows'] as $r) {                                   // read back
        $k = rows($m, 'SELECT keyword FROM oc_seo_url WHERE seo_url_id=' . (int)$r['seo_url_id']);
        if ($k[0]['keyword'] !== $r['new']) throw new RuntimeException("{$r['seo_url_id']}: keyword differs after the write");
        if (!rows($m, 'SELECT 1 FROM oc_seo_url_generator_redirects WHERE seo_url_old=' . e($m, $r['old']) . ' AND seo_url_actual=' . e($m, $r['new']))) throw new RuntimeException("{$r['seo_url_id']}: no redirect row");
    }
    if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say($m->db_name . ': ' . count($PL['rows']) . ' keywords, ' . count($J['redir_new']) . ' redirect rows, ' . count($J['redir_moved']) . ' redirect rows moved, journal ' . $jf);
