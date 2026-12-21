<?php /** urls.php <config.php> <cards json> <urls.tsv> <slugs.txt>: SEO addresses of the cards (pid, language, keyword). Read only. lsphp74 */
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8'); $c = json_decode(file_get_contents($argv[2]), true); $a = ''; $b = '';
foreach ($m->query("SELECT query, language_id, keyword FROM oc_seo_url WHERE store_id=0 AND query IN ('product_id=" . implode("','product_id=", array_map('intval', array_keys($c))) . "')") as $r) { $a .= substr($r['query'], 11) . "\t{$r['language_id']}\t{$r['keyword']}\n"; $b .= $r['keyword'] . "\n"; }
file_put_contents($argv[3], $a); file_put_contents($argv[4], $b); echo substr_count($a, "\n"), " addresses\n";
