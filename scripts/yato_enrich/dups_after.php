<?php
/** dups_after.php plan|apply <config.php> <save dir> <.htaccess>: owner's order 2026-12-21, ls, after dups_merge.php. (1) 301 from the pages of the switched-off duplicates to the kept cards, both languages;
 *  (2) YT-7201 (880031) back on the supplier import: upc V-, stock and price as the import sets them (feed UAH / 45), specials keep their share; (3) fitting 879608 gives up the code of the gun YT-2370
 *  (the import skips a code that two cards hold; the fitting has no code of its own in the feed or in the TOYA parts list). Journal and a copy of .htaccess go to the save dir. lsphp74 */
$cmd = $argv[1]; require $argv[2]; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT); if (DB_DATABASE !== 'ls') exit("ls only\n");
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$rows = function ($q) use ($m) { return $m->query($q)->fetch_all(MYSQLI_ASSOC); };
$slug = function ($id) use ($rows) { $o = array(); foreach ($rows("SELECT language_id l, keyword k FROM oc_seo_url WHERE store_id=0 AND query='product_id=" . (int)$id . "'") as $r) $o[$r['l']] = $r['k']; return $o; };
$ht = file_get_contents($argv[4]); $add = array(); $urls = array();
foreach (json_decode(file_get_contents($argv[3] . '/dups_plan.json'), true) as $p) { $st = $rows("SELECT (SELECT status FROM oc_product WHERE product_id=" . (int)$p['dup'] . ") d, (SELECT status FROM oc_product WHERE product_id=" . (int)$p['keep'] . ") k")[0];
    if ($st['d'] !== '0' || $st['k'] !== '1') exit("$p[dup] -> $p[keep]: wrong status\n"); $a = $slug($p['dup']); $b = $slug($p['keep']);
    foreach (array(2 => '/', 3 => '/uk/') as $l => $pre) { if (empty($a[$l]) || empty($b[$l]) || $a[$l] === $b[$l]) exit("$p[dup] -> $p[keep]: slug, language $l\n"); if (preg_match('~[^A-Za-z0-9_-]~', $a[$l] . $b[$l])) exit("$p[dup]: odd slug\n");
        foreach (array($a[$l], $b[$l]) as $s) if (preg_match('~^Redirect\w*\s+301\s+\^?' . preg_quote($pre . $s, '~') . '(/\?\$)?\s~m', $ht)) exit("$pre$s already has a rule\n");
        if (preg_match('~^Redirect.*\s' . preg_quote($pre . $a[$l], '~') . '\s*$~m', $ht)) echo "note: an older rule leads to $pre{$a[$l]}\n";
        $add[] = 'RedirectMatch 301 ^' . $pre . $a[$l] . '/?$ ' . $pre . $b[$l]; $urls[] = "$pre{$a[$l]}\t$pre{$b[$l]}"; } }
$anchor = 'RedirectMatch 301 ^/shpatel-iz-nerzhaveyushei-ctali-150mm-c-zubom-8x8mm-intertool-kt-2158/?$'; if (substr_count($ht, $anchor) !== 1) exit("anchor\n");
$pos = strpos($ht, "\n", strpos($ht, $anchor)) + 1; $eol = $ht[$pos - 2] === "\r" ? "\r\n" : "\n"; $new = substr($ht, 0, $pos) . implode($eol, $add) . $eol . substr($ht, $pos);
echo count($add), " rules\n", implode("\n", array_slice($add, 0, 4)), "\n";
$old = array('product' => $rows("SELECT product_id,upc,quantity,price,date_modified FROM oc_product WHERE product_id IN (880031,879608)"), 'special' => $rows("SELECT * FROM oc_product_special WHERE product_id=880031"));
if ($rows("SELECT 1 FROM oc_product WHERE upc IN ('V-YT-7201','1V-YT-2370')")) exit("code taken\n"); foreach ($old['product'] as $r) if ($r['upc'] !== ($r['product_id'] == 880031 ? '1V-YT-7201' : 'V-YT-2370')) exit("upc changed\n");
if ($cmd === 'apply') { $t = date('Ymd_His'); if (!file_put_contents("$argv[3]/dups_after_before_ls_$t.json", json_encode($old)) || !copy($argv[4], "$argv[3]/htaccess_before_ls_$t")) exit("journal\n"); }
$price = 1350 / 45; $was = (float)$rows("SELECT price FROM oc_product WHERE product_id=880031")[0]['price']; $m->begin_transaction();
$m->query("UPDATE oc_product_special SET price=ROUND(price/$was*$price,2) WHERE product_id=880031"); $m->query("UPDATE oc_product SET upc='V-YT-7201', quantity=123, price=$price, date_modified=NOW() WHERE product_id=880031");
$m->query("UPDATE oc_product SET upc='1V-YT-2370', date_modified=NOW() WHERE product_id=879608");
foreach ($rows("SELECT p.product_id,p.upc,p.quantity,p.price,GROUP_CONCAT(s.price) special FROM oc_product p LEFT JOIN oc_product_special s USING(product_id) WHERE p.product_id IN (880031,879608,879534) GROUP BY 1,2,3,4") as $r) echo json_encode($r), "\n";
if ($cmd === 'apply') { $m->commit(); if (file_put_contents($argv[4], $new) !== strlen($new)) exit("HTACCESS WRITE FAILED\n"); file_put_contents("$argv[3]/dups_urls.tsv", implode("\n", $urls) . "\n"); echo "written, journal $t\n"; } else { $m->rollback(); echo "plan only\n"; }
