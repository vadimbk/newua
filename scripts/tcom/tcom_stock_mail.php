<?php
/**
 * Letter to the managers (config_email of the site): the stock update of tcom_stock_cron.sh did not go through.
 * The only letter there is (Vadym 2026-12-20: lists of changed stock are spam for the managers). The Ukrainian text is
 * kept in tcom_stock_mail.json.
 *
 *   fail --config=<cfg> --log=<file with the reason> [--print] [--to=<address>]
 * --print shows the letter instead of sending it. Letters leave the prod site only; on any other database they are printed.
 * --to replaces the recipient (delivery test: www-data@localhost.localdomain stays on the server).
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts();
if ($o['_cmd'] !== 'fail') fail('command: fail');
$m = db_connect(need($o, 'config'), true);
$T = json_decode((string)file_get_contents(__DIR__ . '/tcom_stock_mail.json'), true);
if (!$T) fail('tcom_stock_mail.json cannot be read');
$set = array_column(rows($m, "SELECT `key`, value FROM oc_setting WHERE store_id=0 AND `key` IN ('config_email','config_name')"), 'value', 'key');
$subject = $T['fail_subject'];
$body = sprintf($T['fail_body'], date('d.m.Y H:i'), trim((string)file_get_contents(need($o, 'log'))));
$to = isset($o['to']) ? (string)$o['to'] : $set['config_email'];
if (isset($o['print']) || ($m->db_name !== 'radioshop' && !isset($o['to']))) { say("--- letter, not sent\nSubject: $subject\n\n$body\n---"); exit(0); }
if (!filter_var($to, FILTER_VALIDATE_EMAIL)) fail('mail: no recipient address');
$b64 = function ($s) { return '=?UTF-8?B?' . base64_encode($s) . '?='; };
$ok = mail($to, $b64($subject), chunk_split(base64_encode($body)), implode("\r\n", array('MIME-Version: 1.0', 'From: ' . $b64(oc_plain($set['config_name'])) . ' <' . $set['config_email'] . '>',
    'Content-Type: text/plain; charset=UTF-8', 'Content-Transfer-Encoding: base64', 'Auto-Submitted: auto-generated')));
if (!$ok) fail('mail: the server did not accept the letter');
say("mail: letter handed over to the mail server, subject: $subject");
