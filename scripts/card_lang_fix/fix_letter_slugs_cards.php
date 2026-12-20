<?php
/**
 * Three owner-approved fixes, 2026-12-20:
 *  1. Shop rating request letter: the stored text becomes Ukrainian like its subject; two typos in the uk-ua file.
 *  2. Nine slugs duplicated between two removed blog modules (news_id, simple_blog_article_id): the dead rows are
 *     deleted, six old addresses get a 301 to the live article on the same subject.
 *  3. Cards 7810858 and 7810866: one text on ls and prod, facts checked against the supplier's page.
 * The script is idempotent.
 *
 * Usage: lsphp74 fix_letter_slugs_cards.php --root=/var/www/ls.radio-shop.com.ua [--apply]
 */
$o = getopt('', array('root:', 'apply'));
if (empty($o['root'])) { fwrite(STDERR, "usage: --root=<site root> [--apply]\n"); exit(2); }
$root = rtrim($o['root'], '/');
require $root . '/html/config.php';
$apply = isset($o['apply']);

function store($html)
{
    $s = htmlspecialchars($html, ENT_QUOTES, 'UTF-8', true);
    if (html_entity_decode($s, ENT_QUOTES, 'UTF-8') !== $html) { fwrite(STDERR, "store round-trip failed\n"); exit(1); }
    return $s;
}

$letter = "<h4>[customer_name]! Дякуємо Вам за покупку в нашому інтернет-магазині [store_name_link].</h4>\n"
    . "<p>Ви можете залишити відгук і оцінити нашу роботу тут: [ratings_link].</p>\n"
    . "<p>З повагою, [store_name_link].</p>";
$cards = array(
    7810858 => array(
        2 => "<p>Угловое монтажное гнездо F Tcom предназначено для соединения коаксиального кабеля с оборудованием. Устанавливается на плату с помощью пайки.</p>\n<ul>\n<li>Бренд: Tcom</li>\n<li>Тип разъема: гнездо F</li>\n<li>Исполнение: монтажное, угловое</li>\n<li>Монтаж: на плату, под пайку</li>\n<li>Материал корпуса: латунь</li>\n</ul>",
        3 => "<p>Кутове монтажне гніздо F Tcom призначене для з'єднання коаксіального кабелю з обладнанням. Встановлюється на плату за допомогою паяння.</p>\n<ul>\n<li>Бренд: Tcom</li>\n<li>Тип роз'єму: гніздо F</li>\n<li>Виконання: монтажне, кутове</li>\n<li>Монтаж: на плату, під паяння</li>\n<li>Матеріал корпусу: латунь</li>\n</ul>",
    ),
    7810866 => array(
        2 => "<p>Корпус для четырех батареек типа АА предназначен для питания различных устройств. Подключается проводами длиной 150 мм.</p>\n<ul>\n<li>Бренд: Tcom</li>\n<li>Исполнение: двухсторонний, без крышки</li>\n<li>Длина проводов: 150 мм</li>\n<li>Размеры: 20 х 20 х 51 мм</li>\n<li>Материал: пластик, металл</li>\n</ul>",
        3 => "<p>Корпус для чотирьох батарейок типу АА призначений для живлення різних пристроїв. Підключається проводами завдовжки 150 мм.</p>\n<ul>\n<li>Бренд: Tcom</li>\n<li>Виконання: двосторонній, без кришки</li>\n<li>Довжина проводів: 150 мм</li>\n<li>Розміри: 20 х 20 х 51 мм</li>\n<li>Матеріал: пластик, метал</li>\n</ul>",
    ),
);
$dead = array('3d-rychka', 'chto-takoe-voltmetr', 'girobord', 'invertor', 'kolonki-svoimi-rykami', 'lykey852dplus-vs-lykey852dplusfan', 'novi4ky-dla-paiki', 'rca-colors', 'remont-nayshnikov');
$redirects = array(
    'chto-takoe-voltmetr' => 'chto-takoe-voltmetr-blog',
    'invertor' => 'chto-takoe-invertor-toka-12-220-v',
    'lykey852dplus-vs-lykey852dplusfan' => 'sravnitelnyj-obzor-payalnyh-stantsij-lukey-852d-i-lukey-852d-fan',
    'remont-nayshnikov' => 'remont-naushnikov-podklyuchaem-razem-jack-3-5',
    'novi4ky-dla-paiki' => 'chto-nuzhno-dlya-pajki-novichku',
    'kolonki-svoimi-rykami' => 'samodelnye-kolonki-dlya-doma-s-ispolzovaniem-avtomobilnyh-dinamikov',
);

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');
$upd = array(); // table, where, field, old, new
$s = $db->query("SELECT setting_id, value FROM " . DB_PREFIX . "setting WHERE code = 'shop_rating' AND `key` = 'shop_rating_request_text'")->fetch_all(MYSQLI_ASSOC);
if (count($s) !== 1) { fwrite(STDERR, "expected one letter row\n"); exit(1); }
if ($s[0]['value'] !== store($letter)) { $upd[] = array('setting', 'setting_id = ' . (int)$s[0]['setting_id'], 'value', $s[0]['value'], store($letter)); }
foreach ($cards as $id => $l) {
    foreach ($l as $lang => $text) {
        $r = $db->query("SELECT description FROM " . DB_PREFIX . "product_description WHERE product_id = $id AND language_id = $lang")->fetch_row();
        if (!$r) { fwrite(STDERR, "no card $id/$lang\n"); exit(1); }
        if ($r[0] !== store($text)) { $upd[] = array('product_description', "product_id = $id AND language_id = $lang", 'description', $r[0], store($text)); }
    }
}
$rows = $db->query("SELECT * FROM " . DB_PREFIX . "seo_url WHERE keyword IN ('" . implode("','", $dead) . "')")->fetch_all(MYSQLI_ASSOC);
foreach ($rows as $r) {
    if (!preg_match('/^(news_id|simple_blog_article_id)=\d+$/', $r['query'])) { fwrite(STDERR, "live row under {$r['keyword']}: {$r['query']}\n"); exit(1); }
}
foreach ($redirects as $to) {
    $n = $db->query("SELECT a.status FROM " . DB_PREFIX . "seo_url u JOIN " . DB_PREFIX . "oct_blogarticle a ON u.query = CONCAT('blogarticle_id=', a.blogarticle_id) WHERE u.keyword = '$to' AND u.language_id = 2")->fetch_row();
    if (!$n || $n[0] != 1) { fwrite(STDERR, "target is not a live article: $to\n"); exit(1); }
}
$files = array();
$f = $root . '/html/catalog/language/uk-ua/information/shop_rating.php';
$old = file_get_contents($f);
$new = str_replace(array('Ви можете Залишити відгук і оцінити нашу роботу тут [ratings_link]', 'З Повагою до Вас, [store_name_link]'), array('Ви можете залишити відгук і оцінити нашу роботу тут: [ratings_link]', 'З повагою, [store_name_link]'), $old);
if ($new !== $old) { $files[$f] = array($old, $new); }
$f = $root . '/html/.htaccess';
$old = file_get_contents($f);
$add = '';
foreach ($redirects as $from => $to) {
    $line = "RedirectMatch 301 ^/$from/?\$ /$to";
    if (!preg_match('/^' . preg_quote($line, '/') . '\r?$/m', $old)) { $add .= $line . "\n"; }
}
if ($add !== '') {
    // the file has mixed line endings: the new lines take the ending of the line they follow
    $anchor = '/^' . preg_quote('RedirectMatch 301 ^/uk/chto-takoe-voltmetr-blog/?$ /uk/shcho-take-voltmetr', '/') . '(\r?\n)/m';
    if (preg_match_all($anchor, $old, $m, PREG_OFFSET_CAPTURE) !== 1) { fwrite(STDERR, "anchor not found in .htaccess\n"); exit(1); }
    $pos = $m[0][0][1] + strlen($m[0][0][0]);
    $files[$f] = array($old, substr($old, 0, $pos) . str_replace("\n", $m[1][0][0], $add) . substr($old, $pos));
}
echo DB_DATABASE, ': updates ', count($upd), ', dead slug rows ', count($rows), ', files ', count($files), "\n";
if (!$apply || (!$upd && !$rows && !$files)) { exit(0); }

$dir = '/var/www/radio-shop.com.ua/save/letter_slugs_cards_' . DB_DATABASE . '_' . date('Ymd_His') . '_' . getmypid();
if (!mkdir($dir, 0770)) { exit(1); }
$json = json_encode(array('updates' => $upd, 'deleted_seo_url' => $rows), JSON_UNESCAPED_UNICODE);
if (!$json || file_put_contents("$dir/rows.json", $json) !== strlen($json)) { fwrite(STDERR, "backup failed\n"); exit(1); }
foreach ($files as $f => $x) { if (file_put_contents("$dir/" . basename($f), $x[0]) !== strlen($x[0])) { fwrite(STDERR, "backup failed\n"); exit(1); } }
$db->begin_transaction();
foreach ($upd as $u) {
    $st = $db->prepare('UPDATE ' . DB_PREFIX . "{$u[0]} SET `{$u[2]}` = ? WHERE {$u[1]} AND `{$u[2]}` = ?");
    $st->bind_param('ss', $u[4], $u[3]);
    if (!$st->execute() || $st->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "not updated, rolled back: {$u[0]} {$u[1]} {$db->error}\n"); exit(1); }
}
foreach ($rows as $r) {
    if (!$db->query("DELETE FROM " . DB_PREFIX . "seo_url WHERE seo_url_id = " . (int)$r['seo_url_id'] . " AND query = '" . $db->real_escape_string($r['query']) . "'") || $db->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "not deleted, rolled back: {$r['keyword']}\n"); exit(1); }
}
$db->commit();
foreach ($files as $f => $x) { file_put_contents($f, $x[1]); }
echo "applied, backup $dir\n";
