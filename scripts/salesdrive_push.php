<?php
/**
 * Sends product cards to SalesDrive, the same data an admin save sends.
 * Cards imported straight into the DB never reach SalesDrive: the first order then creates a product there with a name
 * only (no sku, barcode, manufacturer, link). Run this after an import, when names, attributes and pictures are final.
 *
 *   lsphp74 scripts/salesdrive_push.php --root=/var/www/radio-shop.com.ua (--journal=<import journal> | --sku=1,2 | --ids=1,2)
 *           [--batch=20] [--show] [--send] [--barcode-only | --no-price]
 * Without --send nothing leaves the server. --show prints the cards.
 * --barcode-only sends {id, barcode} and nothing else, for a mass upc change: the full card would also overwrite price,
 * name and "expenses" (cost price, 0 on most site cards while SalesDrive may hold a real one).
 * --no-price sends the card without price, cost price, currency and discount: names, texts, attributes and photos change, money stays.
 * The card is built by the SalesDrive admin module of --root. The DB session is read only. SalesDrive has no test account and
 * staging points to the live one, so sending works only from the prod DB. Disabled cards and cards without sku are skipped:
 * the module would delete the former.
 */
require_once __DIR__ . '/lib/import_common.php';
array_splice($argv, 1, 0, 'push');
$o = opts();
$root = rtrim(need($o, 'root'), '/');
$m = db_connect("$root/html/admin/config.php", true);
$send = isset($o['send']);
if ($send && $m->db_name !== 'radioshop') fail("sending is allowed from radioshop only, this is {$m->db_name}");

if (isset($o['journal'])) {
    $J = json_decode(file_get_contents(need($o, 'journal')), true);
    if (empty($J['product_ids']) || $J['db'] !== $m->db_name) fail("bad journal or another DB (this is {$m->db_name})");
    $where = 'product_id IN (' . implode(',', array_map('intval', $J['product_ids'])) . ')';
    $asked = count($J['product_ids']);
} elseif (isset($o['ids'])) {
    $list = array_unique(array_map('intval', explode(',', need($o, 'ids'))));
    $where = 'product_id IN (' . implode(',', $list) . ')'; $asked = count($list);
} else {
    $list = array_unique(array_map('trim', explode(',', need($o, 'sku'))));
    $where = 'sku IN (' . implode(',', array_map(function ($s) use ($m) { return e($m, $s); }, $list)) . ')'; $asked = count($list);
}
$ids = array(); $skipped = array();
foreach (rows($m, "SELECT p.product_id, TRIM(p.sku) sku, p.status, (SELECT COUNT(*) FROM oc_product x WHERE x.sku=p.sku) same FROM oc_product p WHERE $where ORDER BY product_id") as $r) {
    if ($r['sku'] === '') $skipped[] = "{$r['product_id']}: no sku";
    elseif (!$r['status']) $skipped[] = "{$r['sku']}: disabled";
    elseif ($r['same'] > 1) $skipped[] = "{$r['sku']}: sku used by {$r['same']} cards";
    else $ids[] = (int)$r['product_id'];
}
say("DB={$m->db_name} asked=$asked to send=" . count($ids) . ' skipped=' . count($skipped) . ($send ? '' : ' (dry run, nothing is sent)'));
foreach ($skipped as $s) say("  skip $s");
if (!$ids) exit(0);

// ---- the minimum of OpenCart the module needs
require "$root/html/admin/config.php";
define('VERSION', '3.0.2.0');
$host = parse_url(HTTP_CATALOG, PHP_URL_HOST);
$_SERVER['REQUEST_SCHEME'] = 'https'; $_SERVER['HTTP_HOST'] = $host; $_SERVER['REQUEST_URI'] = '/admin/index.php';
function mod_file($rel) { return is_file(DIR_MODIFICATION . $rel) ? DIR_MODIFICATION . $rel : dirname(DIR_APPLICATION) . "/$rel"; }
class PushRegistry { public $d = array(); public function get($k) { return isset($this->d[$k]) ? $this->d[$k] : null; } public function set($k, $v) { $this->d[$k] = $v; } }
class PushDb {
    private $m; public function __construct($m) { $this->m = $m; }
    public function query($sql) { $r = q($this->m, $sql); $x = new stdClass(); $x->rows = $r === true ? array() : $r->fetch_all(MYSQLI_ASSOC); $x->row = $x->rows ? $x->rows[0] : array(); $x->num_rows = count($x->rows); return $x; }
    public function escape($v) { return $this->m->real_escape_string($v); }
}
class PushConfig { public $d = array(); public function get($k) { return isset($this->d[$k]) ? $this->d[$k] : null; } public function set($k, $v) { $this->d[$k] = $v; } }
class PushCache { public function get($k) { return false; } public function set($k, $v) {} public function delete($k) {} }
class PushLoad {
    private $r; public function __construct($r) { $this->r = $r; }
    public function model($route) {
        $key = 'model_' . str_replace('/', '_', $route);
        if ($this->r->get($key)) return;
        require_once mod_file("admin/model/$route.php");
        $class = 'Model' . preg_replace('/[^a-zA-Z0-9]/', '', $route);
        $this->r->set($key, new $class($this->r));
    }
    public function library($route) { require_once dirname(__DIR__) . "/html/system/library/$route.php"; }
    public function language($route) {}
}
require_once DIR_SYSTEM . 'engine/model.php';
require_once DIR_SYSTEM . 'engine/controller.php';
require_once mod_file('admin/controller/extension/module/salesdrive.php');
$reg = new PushRegistry(); $cfg = new PushConfig();
foreach (rows($m, 'SELECT `key`, value, serialized FROM oc_setting WHERE store_id=0') as $r) $cfg->set($r['key'], $r['serialized'] ? json_decode($r['value'], true) : $r['value']);
$reg->set('db', new PushDb($m)); $reg->set('config', $cfg); $reg->set('cache', new PushCache()); $reg->set('load', new PushLoad($reg));
if ($cfg->get('module_salesdrive_status') != 1) fail('the SalesDrive module is disabled');
if (!$cfg->get('module_salesdrive_product_language')) fail('module_salesdrive_product_language is not set');
$module = new ControllerExtensionModuleSalesdrive($reg);
$create = new ReflectionMethod($module, 'createData'); $create->setAccessible(true);
$sd = new Salesdrive($cfg->get('module_salesdrive_domain'), $cfg->get('module_salesdrive_key'));
$sd->setTimeout(60);

$ok = 0; $failed = 0;
foreach (array_chunk($ids, isset($o['batch']) ? max(1, (int)$o['batch']) : 20) as $n => $chunk) {
    $data = array();
    foreach ($chunk as $id) {
        $info = $reg->get('model_catalog_product')->getProduct($id);
        if (!$info) fail("$id: no description in language " . $cfg->get('config_language_id'));
        foreach (@$create->invoke($module, $info) as $d) {
            if (isset($o['barcode-only'])) { $data[] = array('id' => $d['id'], 'barcode' => $d['barcode']); continue; }
            if (isset($o['no-price'])) unset($d['costPerItem'], $d['expenses'], $d['currency'], $d['discount']);
            // an attribute without a name in the module language: the module sends it nameless
            $named = array_values(array_filter($d['params'], function ($x) { return isset($x['name']) && $x['name'] !== ''; }));
            if (count($named) < count($d['params'])) say("  {$d['id']}: " . (count($d['params']) - count($named)) . ' attribute(s) without a name left out');
            $d['params'] = $named;
            $data[] = $d;
        }
    }
    if (isset($o['show'])) foreach ($data as $d) { if (isset($d['description'])) $d['description'] = mb_strlen($d['description']) . ' chars'; say(json_encode($d, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)); }
    if (!$send) { $ok += count($chunk); continue; }
    if ($n) sleep(1);
    $sd->saveProduct($data);
    $skus = implode(',', array_column($data, 'id'));
    $answer = json_decode($sd->getBody(), true);
    $error = $sd->hasErrors() ? implode('; ', $sd->getErrors()) : (isset($answer['status']) && $answer['status'] === 'success' ? '' : 'unexpected answer: ' . mb_substr($sd->getBody(), 0, 300));
    if ($error !== '') { $failed += count($chunk); say("FAILED $skus: $error"); continue; }
    $ok += count($chunk);
    say("sent $skus: http " . $sd->getHttpCode() . ' ' . mb_substr($sd->getBody(), 0, 300));
}
say(($send ? 'sent' : 'built') . "=$ok failed=$failed");
exit($failed ? 1 : 0);
