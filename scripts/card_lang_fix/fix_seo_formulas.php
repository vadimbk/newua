<?php
/**
 * SeoFormulas OCMOD (oc_modification), applied to the module XML and to the live OCMOD cache:
 *  1. Ukrainian cordless subcategories take title/description from oc_category_description, as their RU
 *     pairs already do. A description that only repeats the category name stays formula-built (UK only).
 *  2. Cities in descriptions are declined: UK "доставка до Вінниці ... та по всій Україні" (owner's wording),
 *     RU "доставка в Винницу ... и по всей Украине".
 *  3. Remaining misspelled Ukrainian cities (Rivne, Kamianske, Kremenchuk).
 *  4. Owner's wording: "купити у Києві ... та в усій Україні" instead of "в Києві ... і по Україні",
 *     in the formulas and in the UK metas of categories and OCFilter landing pages.
 *  5. The root category name is put into the accusative after "замовити / ціна на" (both languages).
 *  6. The same wording in the stored UK metas: "у Києві", "доставкою до Києва, Харкова ...", plus single typos.
 *  7. "интернет-магазин" / "інтернет-магазин" with a hyphen in all formulas.
 * The script is idempotent.
 *
 * Usage: lsphp74 fix_seo_formulas.php --root=/var/www/ls.radio-shop.com.ua [--show] [--apply]
 */
$o = getopt('', array('root:', 'apply', 'show'));
if (empty($o['root'])) { fwrite(STDERR, "usage: --root=<site root> [--apply]\n"); exit(2); }
$root = rtrim($o['root'], '/');
require $root . '/html/config.php';

const UK_PAGES = array('/uk/dryli-shurupokruty', '/uk/perforatory', '/uk/lobzyky', '/uk/akumulyatornyj-instrument/nozhivky',
    '/uk/shlifmashyny', '/uk/akumulyatornyj-pylosos', '/uk/akumulyatory', '/uk/akumulyatornyj-instrument/zaryadni-prystroyi');
const LISTS = array(
    'seoTitleCitiesUkr' => array("'Рівно'" => "'Рівному'", "'Каменському'" => "\"Кам'янському\"", "'Кременчузі'" => "'Кременчуці'"),
    'seoDescriptionCities' => array("'Одесса'" => "'Одессу'", "'Винница'" => "'Винницу'", "'Полтава'" => "'Полтаву'"),
    // genitive after "до"; both the original nominative and the short-lived accusative forms are accepted
    'seoDescriptionCitiesUkr' => array(
        "'Харків'" => "'Харкова'", "'Одеса'" => "'Одеси'", "'Одесу'" => "'Одеси'", "'Дніпро'" => "'Дніпра'",
        "'Львів'" => "'Львова'", "'Кривий Ріг'" => "'Кривого Рогу'", "'Миколаїв'" => "'Миколаєва'", "'Вінниця'" => "'Вінниці'",
        "'Вінницю'" => "'Вінниці'", "'Херсон'" => "'Херсона'", "'Чернігів'" => "'Чернігова'", "'Полтава'" => "'Полтави'",
        "'Полтаву'" => "'Полтави'", "'Черкаси'" => "'Черкас'", "'Хмельницький'" => "'Хмельницького'", "'Суми'" => "'Сум'",
        "'Житомир'" => "'Житомира'", "'Чернівці'" => "'Чернівців'", "'Рівно'" => "'Рівного'", "'Рівне'" => "'Рівного'",
        "'Каменське'" => "\"Кам'янського\"", "\"Кам'янське\"" => "\"Кам'янського\"", "'Кропивницький'" => "'Кропивницького'", "'Івано-Франківськ'" => "'Івано-Франківська'",
        "'Кременчуг'" => "'Кременчука'", "'Кременчук'" => "'Кременчука'", "'Тернопіль'" => "'Тернополя'", "'Луцьк'" => "'Луцька'",
        "'Ужгород'" => "'Ужгорода'",
    ),
);
const ROOTS = "private \$seoRootAccusative = ['Техніка для дому та саду' => 'Техніку для дому та саду', 'Акустика' => 'Акустику', 'Оптика' => 'Оптику', 'Світлодіоди та LED-продукція' => 'Світлодіоди та LED-продукцію', 'Техника для дома и сада' => 'Технику для дома и сада', 'Светодиоды и LED-продукция' => 'Светодиоды и LED-продукцию'];";
const ROOT_OLD = '$rootCategory = $this->getRootCategoryName($categoryInfo[\'category_id\']);';
const ROOT_NEW = '$rootCategory = strtr($this->getRootCategoryName($categoryInfo[\'category_id\']), $this->seoRootAccusative);';
const PHRASES = array(
    '{$citiesDescription} и вся Украина,' => '{$citiesDescription} и по всей Украине,',
    'купити радіотовари в Києві, доставка в {$citiesDescriptionUkr} і вся Україна,' => 'купити радіотовари у Києві, доставка до {$citiesDescriptionUkr} та по всій Україні,',
    'доставка {$citiesDescriptionUkr} та по всій Україні,' => 'доставка до {$citiesDescriptionUkr} та по всій Україні,',
    'купити електротехніку в Києві, {$cityTitleUkr} і по Україні,' => 'купити електротехніку у Києві, {$cityTitleUkr} та в усій Україні,',
    'купити в Києві, {$citiesTitleUkr} і по Україні,' => 'купити у Києві, {$citiesTitleUkr} та в усій Україні,',
    '$citiesDescriptionUkr = (preg_match(\'/^(В|Львів)/u\', $citiesDescriptionUkr) ? \'у \' : \'в \') . rtrim($citiesDescriptionUkr, \', \');' => '$citiesDescriptionUkr = rtrim($citiesDescriptionUkr, \', \');',
);

function transform($s, array &$n)
{
    $n = array('pages' => 0, 'cities' => 0, 'phrases' => 0, 'stub' => 0, 'roots' => 0);
    $s = preg_replace_callback('/(private \$seoOptimizedPages = \[)([^\]]*)(\];)/', function ($m) use (&$n) {
        foreach (UK_PAGES as $p) {
            if (strpos($m[2], '"' . $p . '"') === false) { $m[2] .= ',"' . $p . '"'; $n['pages']++; }
        }
        return $m[1] . $m[2] . $m[3];
    }, $s);
    foreach (LISTS as $name => $map) {
        $s = preg_replace_callback('/private \$' . $name . ' = \[[^\]]*\];/', function ($m) use ($map, &$n) {
            foreach ($map as $old => $new) { $m[0] = str_replace($old, $new, $m[0], $c); $n['cities'] += $c; }
            return $m[0];
        }, $s);
    }
    foreach (PHRASES as $old => $new) { $s = str_replace($old, $new, $s, $c); $n['phrases'] += $c; }
    $s = preg_replace_callback('/(\|\| \$is_default_meta\) \{\s*\$title = \$defaultTitle;\s*)\$description = \$defaultDescription;/', function ($m) {
        return $m[1] . '$description = $this->config->get(\'config_language_id\') == 3 && isset($categoryInfo[\'name\']) && mb_strtolower(trim($defaultDescription)) === mb_strtolower(trim($categoryInfo[\'name\'])) ? $description : $defaultDescription; // UK: a bare category name is not a description';
    }, $s, -1, $n['stub']);
    if (strpos($s, ROOT_OLD) !== false && strpos($s, 'seoRootAccusative') === false) {
        $s = str_replace(ROOT_OLD, ROOT_NEW, $s, $n['roots']);
        $s = preg_replace('/private \$seoTitleCities = \[(\r?\n)/', str_replace('$', '\\$', ROOTS) . '$1$0', $s, 1, $c);
        $n['roots'] += $c;
    }
    return $s;
}

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');
$rows = $db->query("SELECT modification_id, xml FROM " . DB_PREFIX . "modification WHERE name = 'SeoFormulas'")->fetch_all(MYSQLI_ASSOC);
if (count($rows) !== 1) { fwrite(STDERR, "expected one SeoFormulas row\n"); exit(1); }
$id = (int)$rows[0]['modification_id'];
$c = $root . '/storage/modification/catalog/controller/';
$src = array('xml' => $rows[0]['xml'], 'header.php' => file_get_contents($c . 'common/header.php'), 'category.php' => file_get_contents($c . 'product/category.php'));
$path = array('header.php' => $c . 'common/header.php', 'category.php' => $c . 'product/category.php');
// allowed change counts (pages, cities, phrases, stub, roots): from the original, accusative and genitive states
$want = array('xml' => array(array(16, 29, 7, 1, 5), array(0, 23, 3, 0, 5), array(0, 0, 0, 0, 5)),
    'header.php' => array(array(8, 29, 7, 1, 5), array(0, 23, 3, 0, 5), array(0, 0, 0, 0, 5)), 'category.php' => array(array(8, 0, 0, 0, 0)));
$dst = array();
$ok = true;
foreach ($src as $k => $s) {
    $n = array();
    $dst[$k] = preg_replace('/(интернет|інтернет) (?=магазин)/u', '$1-', transform($s, $n), -1, $hyphens);
    echo DB_DATABASE, " $k: ", json_encode($n), ", hyphens $hyphens\n";
    if (array_sum($n) && !in_array(array_values($n), $want[$k], true)) { $ok = false; }
}
$metas = array();
foreach (array('category_description' => 'category_id', 'ocfilter_page_description' => 'ocfilter_page_id') as $table => $key) {
    foreach ($db->query("SELECT $key AS id, meta_title, meta_description FROM " . DB_PREFIX . "$table WHERE language_id = 3")->fetch_all(MYSQLI_ASSOC) as $r) {
        foreach (array('meta_title', 'meta_description') as $f) {
            $t = preg_replace('/(?:(?<= )в )?(?<= )[ву] Києві((?:, [^,.;|]{3,25}?){0,3}) (?:(?:і|й|та) по (?:всій )?|та )Україні/u', 'у Києві$1 та в усій Україні', $r[$f]);
            $t = preg_replace('/(?<![\p{L}])в Києві(?!\p{L})/u', 'у Києві', $t);
            $t = strtr($t, array(
                'на акумуляторної батареї' => 'на акумуляторній батареї',
                'Дніпропетровську' => 'Дніпрі',
                'доставкою у Київ, Харків, Дніпро, Одесу та в будь-яке місто України' => 'доставкою до Києва, Харкова, Дніпра, Одеси та по всій Україні',
                'доставкою в Київ, Харків, Дніпро, Одесу та в будь-яке місто України' => 'доставкою до Києва, Харкова, Дніпра, Одеси та по всій Україні',
            ));
            if ($t === $r[$f]) { continue; }
            if (mb_strlen($t) > 255) { fwrite(STDERR, "too long: $table {$r['id']}\n"); $ok = false; }
            $metas[] = array('table' => $table, 'key' => $key, 'id' => (int)$r['id'], 'field' => $f, 'old' => $r[$f], 'new' => $t);
        }
    }
}
echo 'metas to fix: ', count($metas), "\n";
if (isset($o['show'])) { foreach ($metas as $x) { echo "  {$x['table']} {$x['id']} {$x['field']}: {$x['new']}\n"; } }
if (!$ok) { fwrite(STDERR, "unexpected counts, nothing written\n"); exit(1); }
if (!isset($o['apply']) || ($dst === $src && !$metas)) { exit(0); }

$dir = '/var/www/radio-shop.com.ua/save/seo_formulas_' . DB_DATABASE . '_' . date('Ymd_His') . '_' . getmypid();
if (!mkdir($dir, 0770)) { exit(1); }
$src['metas.json'] = json_encode($metas, JSON_UNESCAPED_UNICODE);
foreach ($src as $k => $s) {
    if (file_put_contents("$dir/$k", $s) !== strlen($s)) { fwrite(STDERR, "backup failed\n"); exit(1); }
}
$st = $db->prepare("UPDATE " . DB_PREFIX . "modification SET xml = ? WHERE modification_id = ?");
$st->bind_param('si', $dst['xml'], $id);
if (!$st->execute()) { fwrite(STDERR, $db->error . "\n"); exit(1); }
if ($db->query("SELECT xml FROM " . DB_PREFIX . "modification WHERE modification_id = $id")->fetch_row()[0] !== $dst['xml']) { fwrite(STDERR, "xml read-back differs\n"); exit(1); }
foreach ($metas as $x) {
    $st = $db->prepare("UPDATE " . DB_PREFIX . "{$x['table']} SET {$x['field']} = ? WHERE {$x['key']} = ? AND language_id = 3 AND {$x['field']} = ?");
    $st->bind_param('sis', $x['new'], $x['id'], $x['old']);
    if (!$st->execute() || $st->affected_rows !== 1) { fwrite(STDERR, "meta not updated: {$x['table']} {$x['id']} " . $db->error . "\n"); exit(1); }
}
foreach ($path as $k => $f) { file_put_contents($f, $dst[$k]); }
echo "applied, backup $dir\n";
