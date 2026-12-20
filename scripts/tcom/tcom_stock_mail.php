<?php
/**
 * Letter to the managers (config_email of the site) about a stock run of tcom_stock_cron.sh. Vadym 2026-12-20: "if something
 * happens, the managers must get a letter". Texts are Ukrainian, so they are kept in tcom_stock_mail.json.
 *
 *   ok   --config=<cfg> --report=<report.tsv> [--warn=<text>]   goods that ran out or came back; no letter when there are none
 *   fail --config=<cfg> --log=<file>                            the update did not go through, with the reason
 * --print shows the letter instead of sending it. Letters leave the prod site only; on any other database they are printed.
 * --to=<address> replaces the recipient (delivery test).
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts();
$m = db_connect(need($o, 'config'), true);
$T = json_decode((string)file_get_contents(__DIR__ . '/tcom_stock_mail.json'), true);
if (!$T) fail('tcom_stock_mail.json cannot be read');
$set = array_column(rows($m, "SELECT `key`, value FROM oc_setting WHERE store_id=0 AND `key` IN ('config_email','config_name')"), 'value', 'key');
$when = date('d.m.Y H:i');

if ($o['_cmd'] === 'fail') {
    $log = trim((string)file_get_contents(need($o, 'log')));
    $subject = $T['fail_subject'];
    $body = sprintf($T['fail_body'], $when, $log);
} elseif ($o['_cmd'] === 'ok') {
    $gone = $back = array();
    $f = file(need($o, 'report'), FILE_IGNORE_NEW_LINES);
    if (!$f) fail('empty report');
    $h = array_flip(explode("\t", array_shift($f)));
    foreach ($f as $l) {
        $r = explode("\t", $l);
        if ($r[$h['action']] !== 'write' || $r[$h['status']] !== '1') continue;
        $a = (int)$r[$h['qty_before']]; $b = (int)$r[$h['qty_supplier']];
        if ($a > 0 && $b === 0) $gone[(int)$r[$h['product_id']]] = $r; elseif ($a <= 0 && $b > 0) $back[(int)$r[$h['product_id']]] = $r;
    }
    $warn = isset($o['warn']) && $o['warn'] !== true ? (string)$o['warn'] : '';
    if (!$gone && !$back && $warn === '') { say('mail: nothing ran out or came back, no letter'); exit(0); }
    $names = array();
    if ($gone || $back) foreach (rows($m, 'SELECT product_id, name FROM oc_product_description WHERE language_id=3 AND product_id IN (' . implode(',', array_keys($gone + $back)) . ')') as $r)
        $names[$r['product_id']] = oc_plain($r['name']);
    $list = function ($L) use ($h, $names) {
        $t = '';
        foreach ($L as $id => $r) $t .= '  ' . $r[$h['sku']] . ' | ' . $r[$h['upc']] . ' | ' . (isset($names[$id]) ? $names[$id] : '') . ' | ' . $r[$h['qty_before']] . ' -> ' . $r[$h['qty_supplier']] . "\n";
        return $t;
    };
    $subject = sprintf($T['ok_subject'], count($gone), count($back));
    $body = sprintf($T['ok_intro'], $when) . "\n\n";
    if ($warn !== '') $body .= sprintf($T['warn'], $warn) . "\n\n";
    if ($gone) $body .= sprintf($T['gone'], count($gone)) . "\n" . $list($gone) . "\n";
    if ($back) $body .= sprintf($T['back'], count($back)) . "\n" . $list($back) . "\n";
    $body .= $T['note'];
} else fail('command: ok | fail');

$to = isset($o['to']) ? (string)$o['to'] : $set['config_email'];
if (isset($o['print']) || ($m->db_name !== 'radioshop' && !isset($o['to']))) { say("--- letter, not sent\nSubject: $subject\n\n$body\n---"); exit(0); }
if (!filter_var($to, FILTER_VALIDATE_EMAIL)) fail('mail: no recipient address');
$b64 = function ($s) { return '=?UTF-8?B?' . base64_encode($s) . '?='; };
$ok = mail($to, $b64($subject), chunk_split(base64_encode($body)), implode("\r\n", array('MIME-Version: 1.0', 'From: ' . $b64(oc_plain($set['config_name'])) . ' <' . $set['config_email'] . '>',
    'Content-Type: text/plain; charset=UTF-8', 'Content-Transfer-Encoding: base64', 'Auto-Submitted: auto-generated')));
if (!$ok) fail('mail: the server did not accept the letter');
say("mail: letter handed over to the mail server, subject: $subject");
