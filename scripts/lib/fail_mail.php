<?php
/**
 * Letter to the managers (config_email of the site): a scheduled script failed (Vadym 2026-12-20: every failure = a letter).
 * Letters leave the prod site only, on any other database they are printed. The Ukrainian texts are in fail_mail.json.
 *
 *   from PHP:  require 'fail_mail.php'; fail_mail('<config.php>', 'tcom|masterclub|intertool', '<reason>');
 *   from bash: php scripts/lib/fail_mail.php --config=<config.php> --task=<task> --log=<file with the reason> [--print]
 */
function fail_mail($config, $task, $reason, $print = false) {
    $t = json_decode((string)file_get_contents(__DIR__ . '/fail_mail.json'), true);
    $c = array();                                                  // read as text: the config of the site may be loaded already
    foreach (array('DB_HOSTNAME', 'DB_USERNAME', 'DB_PASSWORD', 'DB_DATABASE', 'DB_PORT') as $k)
        $c[$k] = preg_match("/define\\(\\s*'$k'\\s*,\\s*'((?:[^'\\\\]|\\\\.)*)'/", (string)file_get_contents($config), $m) ? stripslashes($m[1]) : '';
    $to = 'salesradioshop@gmail.com'; $name = 'Radio Shop';        // used when the database is the thing that failed
    try {
        $db = @new mysqli($c['DB_HOSTNAME'], $c['DB_USERNAME'], $c['DB_PASSWORD'], $c['DB_DATABASE'], (int)($c['DB_PORT'] ?: 3306));
        if (!$db->connect_errno) {
            $db->set_charset('utf8mb4');
            $r = $db->query("SELECT `key`, value FROM oc_setting WHERE store_id=0 AND `key` IN ('config_email','config_name')");
            while ($r && $x = $r->fetch_row()) { if ($x[0] === 'config_email' && $x[1] !== '') $to = $x[1]; if ($x[0] === 'config_name') $name = html_entity_decode($x[1], ENT_QUOTES, 'UTF-8'); }
        }
    } catch (Throwable $e) { }
    $title = isset($t['tasks'][$task]) ? $t['tasks'][$task] : $task;
    $subject = sprintf($t['subject'], $title);
    $body = sprintf($t['body'], $title, date('d.m.Y H:i'), trim($reason));
    if ($print || $c['DB_DATABASE'] !== 'radioshop') { echo "--- letter, not sent\nSubject: $subject\n\n$body---\n"; return true; }
    $b = function ($s) { return '=?UTF-8?B?' . base64_encode($s) . '?='; };
    $ok = mail($to, $b($subject), chunk_split(base64_encode($body)), implode("\r\n", array('MIME-Version: 1.0', 'From: ' . $b($name) . " <$to>",
        'Content-Type: text/plain; charset=UTF-8', 'Content-Transfer-Encoding: base64', 'Auto-Submitted: auto-generated')));
    echo date('Y-m-d H:i:s') . ($ok ? ' letter to the managers handed over' : ' ERROR: the letter was NOT accepted by the mail server') . "\n";
    return $ok;
}
if (PHP_SAPI !== 'cgi-fcgi' && isset($argv[0]) && realpath($argv[0]) === __FILE__) {
    $o = getopt('', array('config:', 'task:', 'log:', 'print'));
    exit(fail_mail($o['config'], $o['task'], (string)@file_get_contents($o['log']), isset($o['print'])) ? 0 : 1);
}
