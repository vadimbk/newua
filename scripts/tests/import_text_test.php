<?php
/**
 * Staging-only end-to-end test of text fields: import -> DB -> admin form -> what a save would store.
 *   lsphp74 scripts/tests/import_text_test.php
 * Imports test cards with each supplier script and removes them with the script's own rollback.
 * The admin save itself is never called: its events post to the live SalesDrive, also from staging. Instead the real form
 * template is rendered, its inputs are read the way a browser does and encoded like OpenCart's Request.
 */
$ROOT = dirname(dirname(__DIR__));
require_once "$ROOT/scripts/lib/import_common.php";
require_once "$ROOT/scripts/lib/attr_common.php";
require_once "$ROOT/scripts/lib/attr_units.php";
$CONFIG = "$ROOT/html/config.php";
$m = db_connect($CONFIG);
if ($m->db_name !== 'ls') fail("staging only, config points to {$m->db_name}");
$TMP = sys_get_temp_dir() . '/import_text_test_' . getmypid();
mkdir($TMP);
$failed = 0;
function check($ok, $what, $detail = '') { global $failed; if (!$ok) $failed++; say(($ok ? 'PASS ' : 'FAIL ') . $what . ($ok || $detail === '' ? '' : "\n     $detail")); }
function run($script, $args, &$out) {
    global $ROOT;
    $cmd = escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg("$ROOT/scripts/$script");
    foreach ($args as $a) $cmd .= ' ' . escapeshellarg($a);
    $lines = array(); exec("$cmd 2>&1", $lines, $code); $out = implode("\n", $lines);
    return $code;
}

// ---- unit checks
check(oc('1/2" A & B <5 з\'єднання &quot;x&quot;') === '1/2&quot; A &amp; B &lt;5 з\'єднання &quot;x&quot;', 'oc(): OpenCart form, no double encoding');
$long = str_repeat('1/2" ', 60);
foreach (array(64, 255) as $n) check(mb_strlen(oc_fit(mb_substr($long, 0, $n), $n)) <= $n && text_defect(oc_fit(mb_substr($long, 0, $n), $n)) === '', "oc_fit(): $n characters with quotes fit, no split entity");
check(text_defect('a 1/2&quo') !== '' && text_defect('a "b') !== '' && text_defect('R&amp;l') === '' && text_defect('AT&amp;T 1/2&quot;') === '', 'text_defect(): finds defects, no false alarms');

// ---- attribute rules (lib/attr_common.php, 2026-12-19 cleanup)
check(attr_clean_value('a<br>b <br/> c;<br>d &amp; <b>e</b>') === 'a; b; c; d & e', 'attr_clean_value(): <br> to "; ", tags and entities gone', attr_clean_value('a<br>b <br/> c;<br>d &amp; <b>e</b>'));
check(attr_clean_name('Емкость аккумулятора, A·ч:') === 'Емкость аккумулятора, А·ч' && attr_clean_name('USB Type-C') === 'USB Type-C', 'attr_clean_name(): Latin lookalikes in Cyrillic words, trailing colon, Latin words kept');
check(attr_lang_defect(2, 'Поліестер') !== '' && attr_lang_defect(3, 'Полиэстер') !== '' && attr_lang_defect(2, 'Полиэстер') === '' && attr_lang_defect(3, '1/2&quot; сталь') === '', 'attr_lang_defect(): wrong-language letters found, no false alarms');
check(attr_key('Вага,  кг') === attr_key('вага кг') && attr_loose_key('Щільність тканини, г/м²') === attr_loose_key('Щільність тканини, г/м2'), 'attr_key()/attr_loose_key(): case, punctuation, superscripts');
$sk = 0; $t = attr_int_targets(array(array('Сила тока', 'А', '5<br>6'), array('Цена', '', '1'), array('Вес', 'кг', '')),
    array(array('', 'А', '5<br>6'), array('Ціна', '', '1'), array('Вага', 'кг', '')), $sk);
check(count($t) === 1 && $t[0]['name_uk'] === 'Сила струму, а' && $t[0]['text_ru'] === '5; 6' && $sk === 1 && attr_int_targets(array(1), array(), $sk) === null,
    'attr_int_targets(): missing UA name filled, price param and empty rows dropped, count mismatch refused', json_encode($t, JSON_UNESCAPED_UNICODE));
check(attr_row_defect(array('name_ru' => 'Размер', 'name_uk' => 'Розмір', 'text_ru' => '', 'text_uk' => '5')) !== '' && attr_row_defect(array('name_ru' => 'Размер', 'name_uk' => 'Розмір', 'text_ru' => '5', 'text_uk' => '5')) === '', 'attr_row_defect(): one-language row refused');
// unit rules (lib/attr_units.php): ranges with the unit after each number, wrong-unit feed pairs, plain numbers by category
check(value_unit('от -30°С до + 60°С', 2) === array('от -30 до + 60', 'c') && value_unit('-10°C~55°C', 2) === array('-10~55', 'c') && value_unit('230 В / 50 Гц', 2) === null
      && num_sig('від -20 до +50') === num_sig('от -20 до +50') && num_sig('50') === '50', 'value_unit()/num_sig(): ranges, two units refused, RU/UK numbers compared');
$S_ = array(attr_key('Размер') . '|' . attr_loose_key('Розмір') => array('mm' => array('Размер, мм', 'Розмір, мм')),
            attr_key('Хвостовик') . '|' . attr_loose_key('Хвостовик') => array('mm' => array('Хвостовик, мм (unused)', 'Хвостовик, мм (unused)')));
$f1 = attr_unit_fold(array('name_ru' => 'Размер', 'name_uk' => 'Розмір', 'text_ru' => '17', 'text_uk' => '17'), $S_, 'Ключи');
$f2 = attr_unit_fold(array('name_ru' => 'Размер', 'name_uk' => 'Розмір', 'text_ru' => '42', 'text_uk' => '42'), $S_, 'Обувь рабочая');
$f3 = attr_unit_fold(array('name_ru' => 'Хвостовик, мм', 'name_uk' => 'Хвостовик, мм', 'text_ru' => 'цилиндрический 6', 'text_uk' => 'циліндричний 6'), $S_, 'Сверла');
check($f1['name_ru'] === 'Размер, мм' && $f2['name_ru'] === 'Размер' && $f3['name_ru'] === 'Хвостовик' && $f3['text_uk'] === 'циліндричний 6 мм',
      'attr_unit_fold(): wrench size to mm, shoe size stays, wrong-unit feed pair renamed with the unit in the value');

// ---- admin form, rendered by the site's own template class
define('DIR_CATALOG', "$ROOT/html/catalog/");
define('DIR_SYSTEM', "$ROOT/html/system/");
define('DIR_TEMPLATE', "$ROOT/html/admin/view/template/");
define('DIR_MODIFICATION', "$ROOT/storage/modification/");
define('DB_PREFIX', 'oc_');
define('DB_DATABASE', $m->db_name);
require "$ROOT/storage/modification/system/library/template/twig.php";
function form_inputs($template, $data) {
    $t = new \Template\Twig();
    $langs = array(array('language_id' => 3, 'code' => 'uk-ua', 'name' => 'uk'), array('language_id' => 2, 'code' => 'ru-ru', 'name' => 'ru'));
    foreach ($data + array('languages' => $langs) as $k => $v) $t->set($k, $v);
    $doc = new DOMDocument();
    @$doc->loadHTML('<?xml encoding="utf-8"?>' . $t->render($template));
    $out = array();
    foreach ($doc->getElementsByTagName('input') as $i) $out[$i->getAttribute('name')] = $i->getAttribute('value');
    return $out;
}
/** Stored value after "open the form, press save". */
function saved($post) { return htmlspecialchars($post, ENT_COMPAT, 'UTF-8'); }
function check_product_form($desc, $what) {
    $in = form_inputs('catalog/product_form', array('product_description' => $desc));
    $bad = array();
    foreach ($desc as $lang => $d) foreach (array('name', 'meta_title', 'tag') as $f) {
        $k = "product_description[$lang][$f]";
        $got = isset($in[$k]) ? saved($in[$k]) : '(no input)';
        if ($got !== oc($d[$f])) $bad[] = "$k: $got";
    }
    check(!$bad, "$what: admin save keeps name, meta_title, tag", implode(' | ', $bad));
}
$raw = 'Головка 1/2" A & B з\'єднання';
check_product_form(array(3 => array('name' => $raw, 'meta_title' => $raw, 'tag' => $raw), 2 => array('name' => $raw, 'meta_title' => $raw, 'tag' => $raw)), 'RAW value in the DB');
$in = form_inputs('catalog/attribute_form', array('attribute_description' => array(3 => array('name' => 'Розмір, "'), 2 => array('name' => 'Размер 1/4&quot;'))));
check($in['attribute_description[3][name]'] === 'Розмір, "' && $in['attribute_description[2][name]'] === 'Размер 1/4"', 'attribute form keeps raw and encoded names');

// ---- the three import scripts
$pid = (int)rows($m, 'SELECT MAX(product_id) x FROM oc_product')[0]['x'];
$cat = (int)rows($m, 'SELECT category_id FROM oc_category WHERE status=1 ORDER BY category_id LIMIT 1')[0]['category_id'];
$known = rows($m, "SELECT r.name ru, u.name uk FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
                   JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=8 AND r.name LIKE '%&quot;%' AND u.name LIKE '%&quot;%' ORDER BY a.attribute_id LIMIT 1")[0];
$counts = function () use ($m) { return rows($m, 'SELECT (SELECT COUNT(*) FROM oc_product) p, (SELECT COUNT(*) FROM oc_product_description) d, (SELECT COUNT(*) FROM oc_attribute) a, (SELECT COUNT(*) FROM oc_attribute_description) ad, (SELECT COUNT(*) FROM oc_product_attribute) pa, (SELECT COUNT(*) FROM oc_seo_url) s')[0]; };
$before = $counts();
foreach (array('gi' => 'GI-', 'intertool' => 'INT-', 'hoegert' => 'BOC-') as $s => $prefix) {
    $script = "{$s}_import_new.php";
    $names = array('ТЕСТ головка 1/2" A & B з\'єднання ' . $s, mb_substr("ТЕСТ $s " . str_repeat('1/2" ', 60), 0, 255));
    $new_attr = "ТЕСТ $s розмір, \""; $new_attr_ru = $s === 'gi' ? $new_attr : "ТЕСТ $s размер, \""; $long_attr = mb_substr("ТЕСТ $s " . str_repeat('3/8" ', 20), 0, 64);
    $products = array();
    foreach ($names as $i => $name) {
        $pid++; $code = "T$pid";
        $products[] = array('product_id' => $pid, 'sku' => "TEST$pid", 'upc' => $prefix . $code, 'supplier_code' => $code, 'supplier_sku' => $code, 'ean' => $code,
            'quantity' => 0, 'image' => '', 'manufacturer' => 'Airkraft', 'price' => 1, 'cost_price' => 1, 'weight' => 0, 'special' => 0.9, 'special_end' => '2026-01-01', 'status' => 0,
            'name_uk' => $name, 'name_ru' => $name, 'description_uk' => '<p>x</p>', 'description_ru' => '<p>x</p>', 'category_uk' => 'A & B', 'category_ru' => 'A & B',
            'category_id' => $cat, 'keyword_uk' => "test-uk-$pid", 'keyword_ru' => "test-ru-$pid", 'gallery' => array(),
            'attributes' => array(
                array('name_uk' => $new_attr, 'name_ru' => $new_attr_ru, 'text_uk' => '1/2"', 'text_ru' => '1/2"', 'attribute_id' => 0),
                array('name_uk' => $long_attr, 'name_ru' => $long_attr, 'text_uk' => '1', 'text_ru' => '1', 'attribute_id' => 0),
                array('name_uk' => oc_plain($known['uk']), 'name_ru' => oc_plain($known['ru']), 'text_uk' => '1', 'text_ru' => '1', 'attribute_id' => 0)));
    }
    $args = array('apply', "--config=$CONFIG", "--payload=$TMP/$s.json", "--journal=$TMP/$s.journal.json");

    $broken = $products; $broken[0]['sku'] = '';
    file_put_contents("$TMP/$s.json", json_encode(array('products' => $broken), JSON_UNESCAPED_UNICODE));
    $code = run($script, $args, $out);
    check($code !== 0 && strpos($out, 'empty sku') !== false && $counts() == $before, "$s: card without sku is refused and rolled back", $out);

    if ($s !== 'gi') {
        $broken = $products; $broken[0]['attributes'][0]['text_ru'] = '';
        file_put_contents("$TMP/$s.json", json_encode(array('products' => $broken), JSON_UNESCAPED_UNICODE));
        $code = run($script, $args, $out);
        check($code !== 0 && (strpos($out, 'text missing in one language') !== false || strpos($out, 'ru attribute missing') !== false) && $counts() == $before, "$s: attribute row without RU text is refused and rolled back", $out);
    }
    file_put_contents("$TMP/$s.json", json_encode(array('products' => $products), JSON_UNESCAPED_UNICODE));
    $code = run($script, $args, $out);
    check($code === 0, "$s: import of quotes, ampersand and 255-character names", $out);
    if ($code !== 0) continue;
    $J = json_decode(file_get_contents("$TMP/$s.journal.json"), true);
    check(count($J['created_attributes']) === 2, "$s: 2 new attributes, the existing one with a quote is reused", json_encode($J['created_attributes'], JSON_UNESCAPED_UNICODE));
    foreach ($products as $i => $p) {
        $desc = array();
        foreach (rows($m, "SELECT language_id, name, meta_title, tag FROM oc_product_description WHERE product_id={$p['product_id']}") as $r) $desc[$r['language_id']] = $r;
        if ($i === 0) check($desc[3]['name'] === oc($p['name_uk']) && $desc[2]['name'] === oc($p['name_ru']), "$s: name stored in full", $desc[3]['name']);
        check_product_form($desc, "$s card " . ($i + 1));
    }
    if ($s === 'gi') {
        file_put_contents("$TMP/map.json", json_encode(array($new_attr => 'ТЕСТ переклад, "', $long_attr => $long_attr . '"'), JSON_UNESCAPED_UNICODE));
        $code = run('gi_attr_uk.php', array($CONFIG, "$TMP/gi.journal.json", "$TMP/map.json"), $out);
        $uk = rows($m, "SELECT name FROM oc_attribute_description WHERE language_id=3 AND attribute_id=" . (int)$J['created_attributes'][0]['attribute_id'])[0]['name'];
        check($code === 0 && strpos($out, 'translated=2') !== false && $uk === 'ТЕСТ переклад, &quot;', 'gi_attr_uk: attributes with a quote are translated and encoded', "$out | $uk");
    }
    $code = run($script, array('rollback', "--config=$CONFIG", "--journal=$TMP/$s.journal.json"), $out);
    check($code === 0 && $counts() == $before, "$s: rollback leaves no test data", $out);
}

// ---- DMPRO writers, without its constructor (license call) and inside a transaction that is rolled back
require "$ROOT/html/system/engine/model.php";
require "$ROOT/html/admin/model/tool/csv_ocext_dmpro.php";
class TestDb {
    private $m; public function __construct($m) { $this->m = $m; }
    public function query($sql) { $r = q($this->m, $sql); if ($r === true) return true; $x = new stdClass(); $x->rows = $r->fetch_all(MYSQLI_ASSOC); $x->row = $x->rows ? $x->rows[0] : array(); $x->num_rows = count($x->rows); return $x; }
    public function escape($v) { return $this->m->real_escape_string($v); }
    public function getLastId() { return $this->m->insert_id; }
}
class TestRegistry { public $db; public function get($k) { return $k === 'db' ? $this->db : null; } }
$reg = new TestRegistry(); $reg->db = new TestDb($m);
$dm = (new ReflectionClass('ModelToolCSVOcextDMPRO'))->newInstanceWithoutConstructor();
$prop = new ReflectionProperty('ModelToolCSVOcextDMPRO', 'registry'); $prop->setAccessible(true); $prop->setValue($dm, $reg);
$id = (int)rows($m, 'SELECT MAX(product_id) x FROM oc_product')[0]['x'];
$html = '<p class="a">x</p>'; $l255 = mb_substr($long, 0, 255);
q($m, 'START TRANSACTION');
try {
    $dm->updateDataToDescriptionTable('product_description', array('name' => $raw, 'meta_title' => $l255, 'tag' => $raw, 'description' => $html), 3, 'product_id', $id);
    $r = rows($m, "SELECT name, meta_title, tag, description FROM oc_product_description WHERE product_id=$id AND language_id=3")[0];
    check($r['name'] === oc($raw) && $r['tag'] === oc($raw) && $r['meta_title'] === oc_fit($l255, 255), 'DMPRO update: name, tag, meta_title encoded and fitted', json_encode($r, JSON_UNESCAPED_UNICODE));
    check($r['description'] === $html, 'DMPRO update: description untouched', $r['description']);
    $dm->updateDataToDescriptionTable('product_description', array('name' => oc($raw)), 3, 'product_id', $id);
    check(rows($m, "SELECT name FROM oc_product_description WHERE product_id=$id AND language_id=3")[0]['name'] === oc($raw), 'DMPRO update: encoded feed value is not encoded twice');
    q($m, "DELETE FROM oc_product_description WHERE product_id=$id AND language_id=3");
    $dm->insertDataToDescriptionTable('product_description', array('name' => $raw, 'featured' => '', 'fimage' => '', 'video1' => '', 'html_slick_listing' => '', 'html_product_right' => '', 'html_product_tab' => '', 'tab_title' => '',
        'description' => $html, 'tag' => '', 'meta_title' => $raw, 'meta_description' => '', 'meta_keyword' => ''), 3, 'product_id', $id);
    check(rows($m, "SELECT name FROM oc_product_description WHERE product_id=$id AND language_id=3")[0]['name'] === oc($raw), 'DMPRO insert: name encoded');
    $find = function ($name) use ($dm) { return (int)$dm->getAttributeOrFilterByIdOrGroupNameAndGroupId(8, 0, $name, 'attribute', 2, array(), array()); };
    $n = (int)$counts()['a'];
    check($find(oc_plain($known['ru'])) === $find($known['ru']) && (int)$counts()['a'] === $n, 'DMPRO: raw and encoded attribute name find the same attribute, no duplicate');
    $a = $find('ТЕСТ dmpro, "');
    check($a && $find('ТЕСТ dmpro, "') === $a && rows($m, "SELECT name FROM oc_attribute_description WHERE attribute_id=$a AND language_id=2")[0]['name'] === 'ТЕСТ dmpro, &quot;', 'DMPRO: new attribute name encoded, found again');
} catch (Exception $ex) { check(false, 'DMPRO block', $ex->getMessage()); }
q($m, 'ROLLBACK');
check($counts() == $before, 'row counts equal the state before the test');

array_map('unlink', glob("$TMP/*")); rmdir($TMP);
say($failed ? "$failed FAILED" : 'ALL PASSED');
exit($failed ? 1 : 0);
