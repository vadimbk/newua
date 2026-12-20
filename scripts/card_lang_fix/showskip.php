<?php // usage: showskip.php <ls|prod> <dry file> ; current value vs planned old/new for skipped fields (read-only)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1] == 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php'); $db->query("SET SESSION TRANSACTION READ ONLY");
$J = json_decode(file_get_contents(__DIR__ . '/data/out.json'), true);
preg_match_all('~skip (\d+)/(\d) (\w+) changed~', file_get_contents($argv[2]), $m, PREG_SET_ORDER);
foreach ($m as [, $p, $l, $f]) { $c = $db->query("select $f from oc_product_description where product_id=$p and language_id=$l")->fetch_row()[0]; echo "$p/$l $f\n  now: " . mb_substr($c, 0, 130) . "\n  old: " . mb_substr($J["$p/$l"][$f]['old'], 0, 130) . "\n  new: " . mb_substr($J["$p/$l"][$f]['new'], 0, 130) . "\n"; }
