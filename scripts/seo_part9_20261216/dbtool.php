<?php
// dump: php dbtool.php dump <config.php> <out.sql.gz> <tablelist.txt> [--data-only] [--readonly]
// load: php dbtool.php load <config.php> <in.sql.gz>
// Credentials go to a 0600 temp defaults file that is removed afterwards; never printed.
[$_, $mode, $cfg, $file] = $argv;
$src = file_get_contents($cfg);
preg_match_all("/define\('(DB_[A-Z]+)',\s*'([^']*)'\)/", $src, $m);
$c = array_combine($m[1], $m[2]);
$dir = sys_get_temp_dir() . '/dbt_' . bin2hex(random_bytes(6)); mkdir($dir, 0700);
$def = "$dir/my.cnf";
file_put_contents($def, sprintf("[client]\nhost=%s\nuser=%s\npassword=\"%s\"\nport=%d\n", $c['DB_HOSTNAME'], $c['DB_USERNAME'], addcslashes($c['DB_PASSWORD'], '"\\'), (int)($c['DB_PORT'] ?? 3306)));
chmod($def, 0600);
$db = escapeshellarg($c['DB_DATABASE']);
if ($mode === 'dump') {
    $tables = array_filter(array_map('trim', file($argv[4])));
    $opts = '--single-transaction --skip-lock-tables --no-tablespaces --skip-triggers --hex-blob --default-character-set=utf8mb4 --quick --extended-insert';
    if (in_array('--data-only', $argv, true)) $opts .= ' --no-create-info --skip-add-locks';
    $cmd = "mariadb-dump --defaults-extra-file=" . escapeshellarg($def) . " $opts $db " . implode(' ', array_map('escapeshellarg', $tables)) . " | gzip -6 > " . escapeshellarg($file) . "; echo \${PIPESTATUS[0]}";
    $rc = trim(shell_exec("bash -c " . escapeshellarg($cmd)));
} elseif ($mode === 'load') {
    $cmd = "zcat " . escapeshellarg($file) . " | mariadb --defaults-extra-file=" . escapeshellarg($def) . " --default-character-set=utf8mb4 $db; echo \${PIPESTATUS[1]}";
    $rc = trim(shell_exec("bash -c " . escapeshellarg($cmd)));
} else { $rc = 'bad mode'; }
unlink($def); rmdir($dir);
echo "$mode db=" . $c['DB_DATABASE'] . " rc=$rc\n";
exit($rc === '0' ? 0 : 1);
