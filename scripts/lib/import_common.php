<?php
/**
 * Helpers shared by the supplier import scripts. Require it, never run it. lsphp74.
 *
 * Text rule: OpenCart stores every admin form field through htmlspecialchars(ENT_COMPAT) and prints it back into
 * <input value="..."> as is. Any script that writes such a field (name, meta_title, meta_description, tag, attribute
 * name) must store the same form, otherwise a raw " (inch sign) cuts the value at the next admin save.
 * Write these fields only through oc_fit(), compare them through same_text().
 */

function fail($msg) { fwrite(STDERR, "ERROR: $msg\n"); exit(1); }
function say($msg) { echo $msg, "\n"; }

function opts() {
    global $argv;
    $o = array('_cmd' => isset($argv[1]) ? $argv[1] : '');
    foreach (array_slice($argv, 2) as $a) {
        if (preg_match('/^--([a-z-]+)(?:=(.*))?$/', $a, $m)) $o[$m[1]] = isset($m[2]) ? $m[2] : true;
        else fail("bad argument: $a");
    }
    return $o;
}
function need($o, $k) { if (!isset($o[$k]) || $o[$k] === true || $o[$k] === '') fail("--$k is required"); return $o[$k]; }

/** Connect using an OpenCart config.php without defining its constants globally. */
function db_connect($config, $read_only = false) {
    $src = file_get_contents($config);
    $c = array();
    foreach (array('DB_HOSTNAME', 'DB_USERNAME', 'DB_PASSWORD', 'DB_DATABASE', 'DB_PORT', 'DB_PREFIX') as $k) {
        if (!preg_match("/define\\(\\s*'$k'\\s*,\\s*'?([^')]*)'?\\s*\\)/", $src, $m)) fail("$k not found in $config");
        $c[$k] = $m[1];
    }
    if ($c['DB_PREFIX'] !== 'oc_') fail('unexpected DB_PREFIX');
    $m = new mysqli($c['DB_HOSTNAME'], $c['DB_USERNAME'], $c['DB_PASSWORD'], $c['DB_DATABASE'], (int)$c['DB_PORT']);
    if ($m->connect_errno) fail('DB connect: ' . $m->connect_error);
    $m->set_charset('utf8mb4');
    if ($read_only) q($m, 'SET SESSION TRANSACTION READ ONLY');
    $m->db_name = $c['DB_DATABASE'];
    return $m;
}
function q($m, $sql) {
    $r = $m->query($sql);
    if ($r === false) throw new RuntimeException($m->error . ' | ' . mb_substr($sql, 0, 300));
    return $r;
}
function rows($m, $sql) { return q($m, $sql)->fetch_all(MYSQLI_ASSOC); }
function e($m, $v) { return "'" . $m->real_escape_string((string)$v) . "'"; }

/** The form OpenCart's Request stores: & " < > encoded, the apostrophe kept, nothing encoded twice. */
function oc($s) { return htmlspecialchars((string)$s, ENT_COMPAT, 'UTF-8', false); }

/** Plain text of a stored field, whether it was stored raw or encoded. */
function oc_plain($s) { return html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'); }

/** oc() limited to the column length. The plain text is shortened, so an entity is never split. */
function oc_fit($s, $max) {
    $out = oc($s);
    if (mb_strlen($out) <= $max) return $out;
    $plain = oc_plain($s);
    do { $plain = mb_substr($plain, 0, -1); $out = oc(rtrim($plain)); } while (mb_strlen($out) > $max);
    return $out;
}

/** True when two field values are the same text, raw or encoded. */
function same_text($a, $b) { return oc_plain($a) === oc_plain($b); }

/**
 * Last check of an import, inside its transaction: throws, so the caller rolls back.
 * $ids are the inserted products, $attribute_ids the attributes created by the run.
 */
function verify_import_text($m, $ids, $attribute_ids) {
    $bad = array();
    $in = implode(',', array_map('intval', $ids));
    foreach (rows($m, "SELECT p.product_id, TRIM(p.sku) sku, GROUP_CONCAT(d.language_id ORDER BY d.language_id) langs
                       FROM oc_product p LEFT JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id IN (2,3) AND TRIM(d.name)<>''
                       WHERE p.product_id IN ($in) GROUP BY p.product_id, p.sku") as $r) {
        if ($r['sku'] === '') $bad[] = "{$r['product_id']}: empty sku";
        if ($r['langs'] !== '2,3') $bad[] = "{$r['product_id']}: ru or uk name missing";
    }
    $fields = array('name', 'meta_title', 'meta_description', 'tag');
    foreach (rows($m, "SELECT product_id, language_id, " . implode(', ', $fields) . " FROM oc_product_description WHERE product_id IN ($in)") as $r)
        foreach ($fields as $f) if ($why = text_defect($r[$f])) $bad[] = "{$r['product_id']}/{$r['language_id']} $f: $why";
    $attribute_ids = array_filter(array_map('intval', $attribute_ids));
    if ($attribute_ids)
        foreach (rows($m, 'SELECT attribute_id, language_id, name FROM oc_attribute_description WHERE attribute_id IN (' . implode(',', $attribute_ids) . ')') as $r)
            if ($why = text_defect($r['name'])) $bad[] = "attribute {$r['attribute_id']}/{$r['language_id']}: $why";
    if ($bad) throw new RuntimeException(count($bad) . ' text defects: ' . implode('; ', array_slice($bad, 0, 10)));
    say('text check: ok');
}
function text_defect($s) {
    if (strpbrk($s, '"<>') !== false) return 'raw " < or >';
    if (preg_match('/&(q|qu|quo|quot|a|am|amp|l|lt|g|gt|#\d*)?$|&amp;(qu|quo|quot|am|amp|lt|gt|#\d+)$/', $s)) return 'cut inside an entity';
    return '';
}
