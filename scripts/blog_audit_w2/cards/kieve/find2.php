<?php
// Usage: php find2.php <config.php> ; read-only list of "Bystraya dostavkoy" in product descriptions
require $argv[1];
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $db->set_charset('utf8mb4');
$n = "\u{0411}\u{044B}\u{0441}\u{0442}\u{0440}\u{0430}\u{044F} \u{0434}\u{043E}\u{0441}\u{0442}\u{0430}\u{0432}\u{043A}\u{043E}\u{0439}";
foreach (array('name', 'description', 'meta_title', 'meta_description', 'meta_keyword') as $c) {
  $r = $db->query("SELECT product_id, language_id, `$c` FROM oc_product_description WHERE `$c` LIKE '%$n%' ORDER BY product_id, language_id");
  while ($x = $r->fetch_row()) echo "$x[0]\t$x[1]\t$c\t", str_replace(array("\r", "\n", "\t"), ' ', mb_substr($x[2], 0, 170)), "\n";
}
