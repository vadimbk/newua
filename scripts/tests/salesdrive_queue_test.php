<?php
/**
 * Test of the SalesDrive order queue (catalog/controller/extension/module/salesdrive.php) on STAGING only.
 *
 * Runs the real controller from storage/modification inside a CLI catalog context (registry, config, DB,
 * startup/startup; no DB events, no session start). SalesDrive is replaced by a scripted fake client, so no
 * order ever reaches the live CRM. The only real SalesDrive calls are read-only order list lookups (--live-lookup).
 * The alert e-mail goes to www-data@localhost (local Postfix delivery, /var/mail/www-data).
 * Uses existing staging orders read-only, removes every queue row it creates, restores the custom_field it touches.
 *
 * Usage: lsphp74 scripts/tests/salesdrive_queue_test.php --a=<id> --b=<id> --c=<id> --d=<id> --f=<id> --h=<id> --j=<id>
 *        --many=<id with several histories> --unconfirmed=<id with order_status_id 0> [--live-lookup]
 */

$opts = getopt('', array('a:', 'b:', 'c:', 'd:', 'f:', 'h:', 'j:', 'many:', 'unconfirmed:', 'live-lookup'));
foreach (array('a', 'b', 'c', 'd', 'f', 'h', 'j', 'many', 'unconfirmed') as $k) {
    if (empty($opts[$k])) {
        fwrite(STDERR, "missing --$k\n");
        exit(2);
    }
}

$_SERVER['HTTP_HOST'] = 'ls.radio-shop.com.ua';
$_SERVER['SERVER_NAME'] = 'ls.radio-shop.com.ua';
$_SERVER['SERVER_PORT'] = 443;
$_SERVER['HTTPS'] = 'on';
$_SERVER['REQUEST_METHOD'] = 'GET';
$_SERVER['REQUEST_URI'] = '/';
$_SERVER['REMOTE_ADDR'] = '127.0.0.1';
$_SERVER['HTTP_USER_AGENT'] = 'salesdrive-queue-test';

$root = dirname(__DIR__, 2);
chdir($root . '/html');
define('VERSION', '3.0.2.0');
require $root . '/html/config.php';
if (DB_DATABASE !== 'ls') {
    fwrite(STDERR, "staging only (DB ls), got " . DB_DATABASE . "\n");
    exit(2);
}
require DIR_SYSTEM . 'startup.php';

// --- catalog context, a trimmed copy of system/framework.php ---
$registry = new Registry();
$config = new Config();
$config->load('default');
$config->load('catalog');
$registry->set('config', $config);
$registry->set('log', new Log($config->get('error_filename')));
date_default_timezone_set($config->get('date_timezone'));
$registry->set('event', new Event($registry));
$loader = new Loader($registry);
$registry->set('load', $loader);
$registry->set('request', new Request());
$registry->set('response', new Response());
$registry->set('db', new DB($config->get('db_engine'), $config->get('db_hostname'), $config->get('db_username'), $config->get('db_password'), $config->get('db_database'), $config->get('db_port')));
$registry->set('session', new Session($config->get('session_engine'), $registry));
$registry->set('cache', new Cache($config->get('cache_engine'), $config->get('cache_expire')));
$registry->set('language', new Language($config->get('language_directory')));
$registry->set('document', new Document());
$startup = new Action('startup/startup');
$startup->execute($registry);

$db = $registry->get('db');
require_once modification(DIR_APPLICATION . 'controller/extension/module/salesdrive.php');

class FakeSalesdrive
{
    public $sent = array();
    public $lookups = array();
    public $add_answers = array();
    public $lookup_answers = array();

    public function addOrder($data)
    {
        $this->sent[] = $data;
        if ($this->add_answers) {
            return array_shift($this->add_answers);
        }
        return array('ok' => false, 'orderId' => null, 'error' => 'fake: no scripted answer');
    }

    public function findOrderIdByExternalId($external_id, $api_key)
    {
        $this->lookups[] = array($external_id, $api_key);
        if ($this->lookup_answers) {
            return array_shift($this->lookup_answers);
        }
        return null;
    }
}

$fails = 0;
function check($label, $condition, $detail = '')
{
    global $fails;
    if (!$condition) {
        $fails++;
    }
    echo ($condition ? 'PASS ' : 'FAIL ') . $label . ($detail !== '' ? '  [' . $detail . ']' : '') . "\n";
}

function fresh_fake()
{
    global $registry;
    $fake = new FakeSalesdrive();
    $registry->set('salesdrive_client', $fake);
    return $fake;
}

function row($order_id)
{
    global $db;
    return $db->query("SELECT * FROM `" . DB_PREFIX . "salesdrive_order` WHERE order_id = " . (int)$order_id)->row;
}

function make_due($order_id)
{
    global $db;
    $db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET next_attempt_at = NOW() - INTERVAL 1 SECOND WHERE order_id = " . (int)$order_id);
}

function controller()
{
    global $registry;
    return new ControllerExtensionModuleSalesdrive($registry);
}

function run_cron()
{
    global $registry, $config;
    $registry->get('request')->get['key'] = $config->get('salesdrive_queue_cron_key');
    $response = new Response();
    $registry->set('response', $response);
    controller()->cron();
    return $response->getOutput();
}

$ok = function ($id) { return array('ok' => true, 'orderId' => $id, 'error' => ''); };
$fail500 = array('ok' => false, 'orderId' => null, 'error' => 'http 500');

$ids = array_map('intval', array($opts['a'], $opts['b'], $opts['c'], $opts['d'], $opts['f'], $opts['h'], $opts['j'], $opts['many'], $opts['unconfirmed']));
$db->query("DELETE FROM `" . DB_PREFIX . "salesdrive_order` WHERE order_id IN (" . implode(',', $ids) . ")");
check('queue table is empty before the test', (int)$db->query("SELECT COUNT(*) n FROM `" . DB_PREFIX . "salesdrive_order`")->row['n'] === 0);
check('module enabled, keys configured', $config->get('module_salesdrive_status') == 1 && $config->get('salesdrive_queue_cron_key') && $config->get('salesdrive_queue_api_key'));
$config->set('salesdrive_queue_alert_email', 'www-data@localhost');

// A: first push succeeds.
$a = (int)$opts['a'];
$fake = fresh_fake();
$fake->add_answers = array($ok(900001));
controller()->eventAddOrderHistory('', array($a));
$r = row($a);
$payload = json_decode($r['payload'], true);
check('A sent on the first attempt', $r['status'] === 'sent' && (int)$r['attempts'] === 1 && (int)$r['sd_order_id'] === 900001, $r['status'] . '/' . $r['attempts']);
check('A no lookup before a fresh push', count($fake->lookups) === 0 && count($fake->sent) === 1);
check('A payload stored, externalId and products present', is_array($payload) && (int)$payload['externalId'] === $a && !empty($payload['products']));
check('A stored payload equals the sent one', $payload == $fake->sent[0]);
controller()->eventAddOrderHistory('', array($a));
check('A a second event does not resend', count($fake->sent) === 1);

// B: HTTP 500, then the retry succeeds with the same payload.
$b = (int)$opts['b'];
$fake = fresh_fake();
$fake->add_answers = array($fail500, $ok(900002));
controller()->eventAddOrderHistory('', array($b));
$r = row($b);
check('B error after HTTP 500, retry planned in about 1 minute', $r['status'] === 'error' && (int)$r['attempts'] === 1 && strtotime($r['next_attempt_at']) > time() && strtotime($r['next_attempt_at']) <= time() + 75, $r['status'] . ' ' . $r['next_attempt_at']);
$out = run_cron();
check('B not retried before next_attempt_at', count($fake->sent) === 1, trim($out));
make_due($b);
$fake->lookup_answers = array(0);
$out = run_cron();
$r = row($b);
check('B retry: lookup first, then resend', count($fake->lookups) === 1 && (int)$fake->lookups[0][0] === $b && count($fake->sent) === 2, trim($out));
check('B retry sent the identical payload', $fake->sent[0] == $fake->sent[1]);
check('B sent after the retry', $r['status'] === 'sent' && (int)$r['attempts'] === 2 && (int)$r['sd_order_id'] === 900002);

// C: HTTP 500, but SalesDrive did create the order: adopt it, no duplicate.
$c = (int)$opts['c'];
$fake = fresh_fake();
$fake->add_answers = array($fail500);
controller()->eventAddOrderHistory('', array($c));
make_due($c);
$fake->lookup_answers = array(777001);
run_cron();
$r = row($c);
check('C existing SD order adopted, nothing resent', count($fake->sent) === 1 && $r['status'] === 'sent' && (int)$r['sd_order_id'] === 777001);

// D + E: lookup fails, then every attempt fails until the site gives up and mails once.
$d = (int)$opts['d'];
$fake = fresh_fake();
$fake->add_answers = array($fail500);
controller()->eventAddOrderHistory('', array($d));
make_due($d);
$fake->lookup_answers = array(null);
run_cron();
$r = row($d);
check('D failed lookup: not sent, counted as an attempt', count($fake->sent) === 1 && $r['status'] === 'error' && (int)$r['attempts'] === 2 && strpos($r['last_error'], 'lookup') !== false, $r['last_error']);
$mail_before = (int)@filesize('/var/mail/www-data');
for ($i = 0; $i < 10; $i++) {
    $r = row($d);
    if ($r['status'] !== 'error') {
        break;
    }
    make_due($d);
    $fake->lookup_answers = array(0);
    $fake->add_answers = array($fail500);
    run_cron();
}
$r = row($d);
check('E gave up after 7 attempts', $r['status'] === 'failed' && (int)$r['attempts'] === 7, $r['status'] . '/' . $r['attempts']);
sleep(3);
$mail = (string)@file_get_contents('/var/mail/www-data', false, null, $mail_before);
$subject_count = preg_match_all('/^Subject: /m', $mail);
check('E exactly one alert e-mail delivered locally', $subject_count === 1 && strpos($mail, 'To: www-data@localhost') !== false, 'messages=' . $subject_count);
$sent_before = count($fake->sent);
$db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET updated_at = NOW() - INTERVAL 1 DAY WHERE order_id = " . $d);
run_cron();
check('E a failed order is never picked again', count($fake->sent) === $sent_before);

// F: a push in flight is skipped; a stale claim (dead push) is retried with a lookup.
$f = (int)$opts['f'];
$fake = fresh_fake();
$db->query("INSERT INTO `" . DB_PREFIX . "salesdrive_order` (order_id, status, attempts, created_at, updated_at) VALUES (" . $f . ", 'sending', 0, NOW(), NOW())");
controller()->eventAddOrderHistory('', array($f));
run_cron();
check('F in-flight claim: event and cron do nothing', count($fake->sent) === 0 && count($fake->lookups) === 0);
$db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET updated_at = NOW() - INTERVAL 6 MINUTE WHERE order_id = " . $f);
$fake->lookup_answers = array(0);
$fake->add_answers = array($ok(900006));
run_cron();
$r = row($f);
check('F stale claim retried with a lookup', count($fake->lookups) === 1 && count($fake->sent) === 1 && $r['status'] === 'sent');

// G: an order with several history rows is never sent by the event (old orders, status changes from SD).
$many = (int)$opts['many'];
$fake = fresh_fake();
controller()->eventAddOrderHistory('', array($many));
check('G later history rows do not send', count($fake->sent) === 0 && !row($many));

// H: a confirmed order whose push never started is sent by the cron, as a fresh push without lookup.
$h = (int)$opts['h'];
$fake = fresh_fake();
$fake->add_answers = array($ok(900008));
$db->query("INSERT INTO `" . DB_PREFIX . "salesdrive_order` (order_id, status, attempts, created_at, updated_at) VALUES (" . $h . ", 'pending', 0, NOW() - INTERVAL 10 MINUTE, NOW() - INTERVAL 10 MINUTE)");
run_cron();
$r = row($h);
check('H never-started push sent by the cron', count($fake->sent) === 1 && count($fake->lookups) === 0 && $r['status'] === 'sent');

// I: an unconfirmed order (status 0) is never sent.
$u = (int)$opts['unconfirmed'];
$fake = fresh_fake();
$db->query("INSERT INTO `" . DB_PREFIX . "salesdrive_order` (order_id, status, attempts, created_at, updated_at) VALUES (" . $u . ", 'pending', 0, NOW() - INTERVAL 10 MINUTE, NOW() - INTERVAL 10 MINUTE)");
run_cron();
check('I unconfirmed order not sent', count($fake->sent) === 0 && row($u)['status'] === 'pending');

// J: eventAddOrder queues the order (custom_field restored afterwards).
$j = (int)$opts['j'];
$raw = $db->query("SELECT custom_field FROM `" . DB_PREFIX . "order` WHERE order_id = " . $j)->row['custom_field'];
$decoded = json_decode($raw, true);
controller()->eventAddOrder('', array(array('custom_field' => is_array($decoded) ? $decoded : array())), $j);
$db->query("UPDATE `" . DB_PREFIX . "order` SET custom_field = '" . $db->escape($raw) . "' WHERE order_id = " . $j);
$r = row($j);
check('J new order queued as pending', $r && $r['status'] === 'pending' && (int)$r['attempts'] === 0);
check('J custom_field restored', $db->query("SELECT custom_field FROM `" . DB_PREFIX . "order` WHERE order_id = " . $j)->row['custom_field'] === $raw);

// K + L: disabled module, wrong cron key.
$fake = fresh_fake();
$config->set('module_salesdrive_status', 0);
$out = run_cron();
check('K disabled module: cron does nothing', strpos($out, 'disabled') !== false && count($fake->sent) === 0, trim($out));
$config->set('module_salesdrive_status', 1);
$registry->get('request')->get['key'] = 'wrong';
$response = new Response();
$registry->set('response', $response);
controller()->cron();
check('L wrong cron key: Forbidden', $response->getOutput() === 'Forbidden');

$db->query("DELETE FROM `" . DB_PREFIX . "salesdrive_order` WHERE order_id IN (" . implode(',', $ids) . ")");
check('queue rows of the test removed', (int)$db->query("SELECT COUNT(*) n FROM `" . DB_PREFIX . "salesdrive_order`")->row['n'] === 0);

// M: real read-only lookups against SalesDrive (exact externalId match).
if (isset($opts['live-lookup'])) {
    $registry->get('load')->library('salesdrive');
    $client = new Salesdrive($config->get('module_salesdrive_domain'), $config->get('module_salesdrive_key'));
    $api_key = $config->get('salesdrive_queue_api_key');
    $cases = array(array('84643', 0), array('846438743', 44902), array('84641', -1));
    foreach ($cases as $case) {
        $found = $client->findOrderIdByExternalId($case[0], $api_key);
        $expected = $case[1] === -1 ? 'an SD id' : (string)$case[1];
        check('M lookup ' . $case[0] . ' -> ' . $expected, $case[1] === -1 ? ($found > 0) : ($found === $case[1]), var_export($found, true));
        sleep(8);
    }
    $found = $client->findOrderIdByExternalId('84641', 'wrong-key');
    check('M wrong API key -> null (lookup failed, never "not found")', $found === null, var_export($found, true));
}

echo $fails ? "\n$fails FAILED\n" : "\nALL PASSED\n";
exit($fails ? 1 : 0);
