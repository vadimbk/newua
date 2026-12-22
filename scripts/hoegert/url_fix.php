<?php
/**
 * New SEO keywords of product cards from their current names (the same transliteration as hoegert_import_new.php), with 301 lines
 * for html/.htaccess. lsphp74.
 *   url_fix.php fix      --config=<config.php> --ids=<pid,pid> [--force=<pid,pid>] --journal=<file.json> --redirects=<file.txt> [--dry-run]
 * Only wrong keywords change: one without the card's own article (the last bracket of the name), one with a suffix -N whose base the
 * new keyword is, and those of --force cards (a fixed name). A right keyword in another transliteration is kept.
 *   url_fix.php rollback --config=<config.php> --journal=<file.json>      (the .htaccess lines are removed by hand)
 * A keyword is taken from another card of the batch only when that card moves away from it; a keyword held outside the batch gets
 * the importer's suffix -2, -3. An old keyword that a card of the batch takes over gets no redirect (it would hide that card).
 * Language 2 = RU at the site root, 3 = UK under /uk/. Category URLs are never touched (product_id queries only). One transaction.
 */
require_once __DIR__ . '/../lib/import_common.php';
$TD = dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/';
require $TD . 'ukr.php'; require $TD . 'rus.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, 'tmp-rollback-' . $r['seo_url_id']) . ' WHERE seo_url_id=' . (int)$r['seo_url_id']);
    foreach ($J as $r) q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, $r['old']) . ' WHERE seo_url_id=' . (int)$r['seo_url_id']);
    q($m, 'COMMIT'); say(count($J) . ' keywords rolled back'); exit;
}
if ($o['_cmd'] !== 'fix') fail('fix | rollback');
$slug = function ($name, $fn) { return trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($fn(html_entity_decode($name, ENT_QUOTES, 'UTF-8')))), '-'); };
$ids = array_map('intval', explode(',', need($o, 'ids'))); $force = isset($o['force']) ? array_map('intval', explode(',', $o['force'])) : array();
$R = array();   // seo_url_id => [pid, lang, old, new]
foreach ($ids as $pid) foreach (array(2 => 'sug_translit_rus', 3 => 'sug_translit_ukr') as $l => $fn) {
    $s = rows($m, "SELECT seo_url_id, keyword FROM oc_seo_url WHERE store_id=0 AND language_id=$l AND query='product_id=$pid'");
    $n = rows($m, "SELECT name FROM oc_product_description WHERE product_id=$pid AND language_id=$l");
    if (count($s) !== 1 || !$n) fail("$pid/$l: keyword or name missing");
    $new = mb_substr($slug($n[0]['name'], $fn), 0, 250); $old = $s[0]['keyword'];
    $art = preg_match('/\(([^()]+)\)\s*$/u', html_entity_decode($n[0]['name'], ENT_QUOTES, 'UTF-8'), $x) ? $slug($x[1], $fn) : '';
    $wrong = in_array($pid, $force) || ($art !== '' && strpos($old, $art) === false) || preg_replace('/-\d+$/', '', $old) === $new && $old !== $new;
    $R[(int)$s[0]['seo_url_id']] = array($pid, $l, $old, $wrong ? $new : $old);
}
$leaving = array(); foreach ($R as $sid => $r) if ($r[2] !== $r[3]) $leaving[$r[2]] = $sid;
$taken = array();
foreach ($R as $sid => &$r) {
    if ($r[2] === $r[3]) continue;
    $base = $r[3]; $k = $base; $i = 2;
    while (true) {
        $h = rows($m, 'SELECT seo_url_id FROM oc_seo_url WHERE keyword=' . e($m, $k));
        $free = !isset($taken[$k]) && (!$h || (isset($R[(int)$h[0]['seo_url_id']]) && isset($leaving[$k])));
        if ($free) break; $k = "$base-$i"; $i++;
    }
    $r[3] = $k; $taken[$k] = true;
}
unset($r);
q($m, 'START TRANSACTION'); $J = array(); $lines = array();
try {
    foreach ($R as $sid => $r) if ($r[2] !== $r[3]) q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, "tmp-url-fix-$sid") . " WHERE seo_url_id=$sid");
    foreach ($R as $sid => $r) {
        if ($r[2] === $r[3]) { say("{$r[0]}/{$r[1]}: {$r[2]} (unchanged)"); continue; }
        q($m, 'UPDATE oc_seo_url SET keyword=' . e($m, $r[3]) . " WHERE seo_url_id=$sid");
        $J[] = array('seo_url_id' => $sid, 'product_id' => $r[0], 'lang' => $r[1], 'old' => $r[2], 'new' => $r[3]);
        $p = $r[1] == 3 ? '/uk/' : '/';
        if (isset($taken[$r[2]])) say("{$r[0]}/{$r[1]}: {$r[2]} -> {$r[3]} (old keyword taken over in this batch: no redirect)");
        else { $lines[] = 'RedirectMatch 301 ^' . $p . preg_quote($r[2], '/') . '/?$ ' . $p . $r[3]; say("{$r[0]}/{$r[1]}: {$r[2]} -> {$r[3]}"); }
    }
    $dup = rows($m, 'SELECT keyword, COUNT(*) n FROM oc_seo_url WHERE keyword LIKE ' . e($m, 'tmp-url-fix-%') . ' OR keyword IN (' . implode(',', array_map(function ($r) use ($m) { return e($m, $r[3]); }, $R)) . ') GROUP BY keyword HAVING n > 1 OR keyword LIKE ' . e($m, 'tmp-url-fix-%'));
    if ($dup) throw new RuntimeException('keyword clash: ' . json_encode($dup));
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run: ' . count($J) . ' keywords, ' . count($lines) . ' redirects'); exit; }
    if (!file_put_contents(need($o, 'journal'), json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    file_put_contents(need($o, 'redirects'), implode("\n", $lines) . "\n");
    q($m, 'COMMIT'); say(count($J) . ' keywords changed, ' . count($lines) . ' redirect lines in ' . $o['redirects']);
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
