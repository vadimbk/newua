<?php
/**
 * Fix the INTERTOOL cards created on 2026-03-31 without sku, without a Russian description
 * and without a manufacturer (product_id 7807698..7807731, found 2026-12-03). The admin list
 * only shows products that have a description in the admin language (ru), so these cards
 * were invisible there while selling on the uk storefront.
 *
 * Per card: internal sku, manufacturer INTERTOOL, uk name gets the "INTERTOOL <code>" tail
 * (meta and tags regenerated, seo keyword untouched), ru name + ru description from the ru
 * feed (or a checked translation from overrides), ru seo keyword, -10% special for customer
 * groups 1 and 2. A card that has an older twin (same supplier code, unhooked or hooked)
 * takes the twin's sku; the twin is disabled, unhooked, gets sku '1'.<sku> and its keywords
 * become 301 redirects to the new card (SEO URL Generator table).
 *
 * Commands (run with /usr/local/lsws/lsphp74/bin/php):
 *
 *   build     --ru=<xml> --prod-config=<config.php> --dev-config=<config.php>
 *             --root=<site root that receives description images> --out=<dir> [--overrides=<json>]
 *             Read-only on both DBs. Writes <out>/payload.json, files.json, preview.csv and
 *             <out>/translate_todo.json for codes that are not in the ru feed.
 *
 *   translate --todo=<json> --env=<.env with VERTEX_*> --overrides=<json>
 *             gemini-3.8-flash (location global) translates the uk texts of the todo list
 *             into ru and merges them into overrides.json (marked in "note").
 *
 *   check-translation --overrides=<json> --source=<json>
 *             Mechanical check of the translations: same HTML tag sequence, same numbers,
 *             no Ukrainian-only letters left.
 *
 *   apply     --config=<config.php> --payload=<json> --journal=<json> [--dry-run]
 *   rollback  --config=<config.php> --journal=<json> [--dry-run]
 *
 * Description images are fetched into --root by build; copy them to the other site with
 * `scripts/intertool_import_new.php sync-files --manifest=<out>/files.json ...`.
 */

require __DIR__ . '/intertool_import_new.php';

define('GEMINI_MODEL', 'gemini-3.8-flash');
define('FIX_FIRST_ID', 7807698);
define('FIX_LAST_ID', 7807731);

/** The broken cards: enabled, hooked, no sku, no ru description. */
function broken_cards($m) {
    return rows($m, "SELECT p.product_id, p.upc, p.price, d.name name_uk FROM oc_product p
        JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=" . LANG_UK . "
        WHERE p.product_id BETWEEN " . FIX_FIRST_ID . " AND " . FIX_LAST_ID . " AND p.status=1 AND TRIM(p.sku)='' AND p.upc LIKE 'INT-%'
          AND NOT EXISTS (SELECT 1 FROM oc_product_description r WHERE r.product_id=p.product_id AND r.language_id=" . LANG_RU . ")
        ORDER BY p.product_id");
}
/** Older cards with the same supplier code (hooked or unhooked), excluding $pid. */
function twin_cards($m, $code, $pid) {
    $out = array();
    foreach (rows($m, 'SELECT product_id, upc, TRIM(sku) sku, status, quantity FROM oc_product WHERE product_id<>' . (int)$pid . ' AND upc LIKE ' . e($m, "%INT-$code%")) as $r)
        foreach (explode(',', $r['upc']) as $t) {
            $t = str_replace(' ', '', $t);
            if (in_array(strtoupper($t), array(strtoupper("INT-$code"), strtoupper("1INT-$code"), strtoupper("1-INT-$code")), true)) { $out[] = $r; break; }
        }
    return $out;
}
function with_tail($name, $code) {
    $name = trim(preg_replace('/\s+/u', ' ', $name));
    if (preg_match('/INTERTOOL ' . preg_quote($code, '/') . '$/u', $name)) return $name;
    // the brand already in the name ("Каталог INTERTOOL 2018"): add the code only
    return mb_stripos($name, 'INTERTOOL') !== false ? "$name $code" : full_name($name, $code, 'INTERTOOL');
}
function redirect_keywords($m) {
    $k = array();
    foreach (rows($m, 'SELECT seo_url_old FROM oc_seo_url_generator_redirects') as $r) $k[mb_strtolower($r['seo_url_old'])] = true;
    return $k;
}
function first_category($m, $pid, $lang) {
    $r = rows($m, "SELECT cd.name FROM oc_product_to_category pc JOIN oc_category_description cd ON cd.category_id=pc.category_id AND cd.language_id=$lang
                   WHERE pc.product_id=" . (int)$pid . " ORDER BY pc.category_id LIMIT 1");
    return $r ? $r[0]['name'] : '';
}

// ---------------------------------------------------------------- build

function fx_build($o) {
    $ru = parse_feed(need($o, 'ru'));
    $root = rtrim(need($o, 'root'), '/');
    $out = rtrim(need($o, 'out'), '/');
    if (!is_dir("$root/image")) fail("$root/image not found");
    $ov = isset($o['overrides']) && is_file($o['overrides']) ? json_decode(file_get_contents($o['overrides']), true) : array();
    if (!is_array($ov)) fail('overrides: invalid JSON');

    $prod = db_connect(need($o, 'prod-config'), true);
    $dev = db_connect(need($o, 'dev-config'), true);
    $bp = broken_cards($prod);
    $bd = broken_cards($dev);
    $sig = function ($l) { return implode(',', array_map(function ($r) { return $r['product_id'] . ':' . $r['upc']; }, $l)); };
    if ($sig($bp) !== $sig($bd)) fail("broken card sets differ\n prod: " . $sig($bp) . "\n dev:  " . $sig($bd));
    say('broken cards: ' . count($bp));

    $kw = taken_keywords($prod) + taken_keywords($dev) + redirect_keywords($prod) + redirect_keywords($dev);
    $sku_next = max(numeric_sku_max($prod), numeric_sku_max($dev)) + 1;
    $special_end = intertool_special_end($prod);
    if (!$special_end) fail('cannot determine special date_end on prod');

    $products = array(); $files = array(); $warn = array(); $cache = array(); $todo = array();
    $stat = array('local_img' => 0, 'external_img' => 0, 'unwrapped_links' => 0);
    $dev_names = array_column($bd, 'name_uk', 'product_id');
    foreach ($bp as $c) {
        $pid = (int)$c['product_id'];
        $code = substr($c['upc'], strlen(UPC_PREFIX));
        $flags = array();
        if ($dev_names[$pid] !== $c['name_uk']) $flags[] = 'uk name differs on dev';
        $x = isset($ov[$code]) ? $ov[$code] : array();

        // twin
        $tp = twin_cards($prod, $code, $pid);
        $td = twin_cards($dev, $code, $pid);
        if (count($tp) > 1 || count($td) > 1) fail("$code: more than one twin");
        if (count($tp) != count($td)) fail("$code: twin exists on one site only");
        $twin = null;
        if ($tp) {
            if ($tp[0]['product_id'] !== $td[0]['product_id'] || $tp[0]['sku'] !== $td[0]['sku']) fail("$code: twin differs between prod and dev");
            if (!preg_match('/^[0-9]+$/', $tp[0]['sku'])) fail("$code: twin sku '{$tp[0]['sku']}' is not numeric");
            $twin = array('product_id' => (int)$tp[0]['product_id'], 'sku' => $tp[0]['sku'], 'keyword_ru' => null);
            // a sound ru keyword of the twin (ends with the code) moves to the card instead of becoming a redirect;
            // truncated or foreign ones (recycled from another product) are redirected
            $kr = array();
            foreach (array($prod, $dev) as $db) { $r = rows($db, "SELECT keyword FROM oc_seo_url WHERE query='product_id={$twin['product_id']}' AND language_id=" . LANG_RU); $kr[] = $r ? $r[0]['keyword'] : null; }
            if ($kr[0] !== null && $kr[0] === $kr[1] && preg_match('/-' . preg_quote(strtolower($code), '/') . '$/', $kr[0])) $twin['keyword_ru'] = $kr[0];
            $flags[] = "twin {$twin['product_id']} (sku {$twin['sku']}) -> disabled, 301" . ($twin['keyword_ru'] ? ', its ru keyword moves to the card' : '');
        }

        // names
        $name_uk = cut(with_tail($c['name_uk'], $code), 255);
        $base_ru = isset($x['name_ru']) ? $x['name_ru'] : (isset($ru[$code]) ? $ru[$code]['name'] : null);
        $desc_ru_src = isset($x['description_ru']) ? $x['description_ru'] : (isset($ru[$code]) ? $ru[$code]['description'] : null);
        if ($base_ru === null || $desc_ru_src === null) {
            // not in the ru feed: needs a translation of the site's uk texts
            $src = rows($prod, "SELECT name, description FROM oc_product_description WHERE product_id=$pid AND language_id=" . LANG_UK)[0];
            $t = array();
            if ($base_ru === null) $t['name'] = $src['name'];
            if ($desc_ru_src === null) $t['description'] = preg_replace('#<style\b[^>]*>.*?</style>#is', '', html_entity_decode($src['description'], ENT_QUOTES, 'UTF-8'));
            $todo[$code] = $t;
            $warn[] = "$code: not in the ru feed, translation needed";
            continue;
        }
        if (!empty($x['note'])) $flags[] = 'override: ' . $x['note'];
        $name_ru = cut(with_tail($base_ru, $code), 255);
        $desc_ru = clean_description($desc_ru_src, $root, $files, $warn, $cache, $stat);
        if (trim(strip_tags($desc_ru)) === '' && strpos($desc_ru, '<img') === false) { $desc_ru = ''; $flags[] = 'description ru: EMPTY (none at supplier)'; }

        // ru keyword: unique across both DBs and the redirect table; may equal the card's own uk keyword
        $own_uk = rows($prod, "SELECT keyword FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=" . LANG_UK);
        $own_uk = $own_uk ? $own_uk[0]['keyword'] : null;
        $k = $twin && $twin['keyword_ru'] ? $twin['keyword_ru'] : cut(slug($name_ru, 'sug_translit_rus'), 250); $base = $k; $n = 2;
        if ($k !== $own_uk && !($twin && $k === $twin['keyword_ru'])) {
            while (isset($kw[mb_strtolower($k)])) { $k = "$base-$n"; $n++; }
            if ($k !== $base) $flags[] = 'seo keyword ru: suffixed';
        }
        $kw[mb_strtolower($k)] = true;

        $products[] = array(
            'product_id' => $pid, 'upc' => $c['upc'], 'code' => $code,
            'sku' => $twin ? $twin['sku'] : (string)$sku_next++, 'twin' => $twin,
            'expect_name_uk' => $c['name_uk'], 'name_uk' => $name_uk, 'name_ru' => $name_ru,
            'description_ru' => $desc_ru, 'keyword_ru' => $k, 'special_end' => $special_end, 'flags' => $flags,
        );
    }

    if (!is_dir($out) && !mkdir($out, 0755, true)) fail("mkdir $out");
    file_put_contents("$out/translate_todo.json", json_encode($todo, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
    file_put_contents("$out/payload.json", json_encode(array('built' => date('c'), 'products' => $products), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
    ksort($files);
    file_put_contents("$out/files.json", json_encode($files, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES));
    $fh = fopen("$out/preview.csv", 'w');
    fwrite($fh, "\xEF\xBB\xBF");
    fputcsv($fh, array('code', 'product_id', 'sku', 'name_uk', 'name_ru', 'desc_ru_chars', 'keyword_ru', 'flags'), ';');
    foreach ($products as $p) fputcsv($fh, array($p['code'], $p['product_id'], $p['sku'], $p['name_uk'], $p['name_ru'],
        mb_strlen(trim(strip_tags($p['description_ru']))), $p['keyword_ru'], implode('; ', $p['flags'])), ';');
    fclose($fh);
    file_put_contents("$out/warnings.txt", implode("\n", $warn) . "\n");
    say('products=' . count($products) . ' to translate=' . count($todo) . ' files=' . count($files) . ' warnings=' . count($warn));
    say('description images: local=' . $stat['local_img'] . ' external(kept)=' . $stat['external_img'] . ' unwrapped links=' . $stat['unwrapped_links']);
    say("special date_end=$special_end  new sku from " . (max(numeric_sku_max($prod), numeric_sku_max($dev)) + 1) . ' to ' . ($sku_next - 1));
}

// ---------------------------------------------------------------- translate / check

function vertex_token($sa) {
    $b64 = function ($s) { return rtrim(strtr(base64_encode($s), '+/', '-_'), '='); };
    $now = time();
    $h = $b64(json_encode(array('alg' => 'RS256', 'typ' => 'JWT')));
    $c = $b64(json_encode(array('iss' => $sa['client_email'], 'scope' => 'https://www.googleapis.com/auth/cloud-platform',
        'aud' => 'https://oauth2.googleapis.com/token', 'iat' => $now, 'exp' => $now + 3600)));
    if (!openssl_sign("$h.$c", $sig, $sa['private_key'], 'sha256WithRSAEncryption')) fail('openssl_sign failed');
    $ch = curl_init('https://oauth2.googleapis.com/token');
    curl_setopt_array($ch, array(CURLOPT_RETURNTRANSFER => 1, CURLOPT_TIMEOUT => 30,
        CURLOPT_POSTFIELDS => http_build_query(array('grant_type' => 'urn:ietf:params:oauth:grant-type:jwt-bearer', 'assertion' => "$h.$c." . $b64($sig)))));
    $r = json_decode(curl_exec($ch), true);
    if (empty($r['access_token'])) fail('no Vertex access token');
    return $r['access_token'];
}
function gemini($env, $sa, $prompt) {
    $url = "https://aiplatform.googleapis.com/v1/projects/{$env['VERTEX_PROJECT_ID']}/locations/global/publishers/google/models/" . GEMINI_MODEL . ':generateContent';
    $ch = curl_init($url);
    $body = array('contents' => array(array('role' => 'user', 'parts' => array(array('text' => $prompt)))),
        'generationConfig' => array('temperature' => 0.1, 'responseMimeType' => 'application/json'));
    curl_setopt_array($ch, array(CURLOPT_RETURNTRANSFER => 1, CURLOPT_TIMEOUT => 900,
        CURLOPT_HTTPHEADER => array('Authorization: Bearer ' . vertex_token($sa), 'Content-Type: application/json'),
        CURLOPT_POSTFIELDS => json_encode($body)));
    $r = json_decode(curl_exec($ch), true);
    if (!isset($r['candidates'][0]['content']['parts'])) fail('Gemini: ' . mb_substr(json_encode($r), 0, 500));
    $txt = '';
    foreach ($r['candidates'][0]['content']['parts'] as $p) if (isset($p['text'])) $txt .= $p['text'];
    $res = json_decode($txt, true);
    if (!is_array($res)) fail('Gemini answer is not JSON: ' . mb_substr($txt, 0, 300));
    return array($res, isset($r['modelVersion']) ? $r['modelVersion'] : GEMINI_MODEL);
}
/** Gemini sometimes returns long HTML JSON-escaped twice (literal "<\/p>" and "\n"); decode that layer. */
function unescape_twice_encoded($s) {
    if (strpos($s, '<\/') === false && strpos($s, '\n') === false) return $s;
    // quotes inside are usually NOT escaped, so json_decode cannot be used; HTML has no real backslashes
    return strtr($s, array('\/' => '/', '\n' => "\n", '\r' => '', '\t' => "\t", '\"' => '"', '\\\\' => '\\'));
}
function fx_translate($o) {
    $todo = json_decode(file_get_contents(need($o, 'todo')), true);
    if (!is_array($todo)) fail('bad todo file');
    if (!$todo) { say('nothing to translate'); return; }
    $ovf = need($o, 'overrides');
    $ov = is_file($ovf) ? json_decode(file_get_contents($ovf), true) : array();
    if (!is_array($ov)) fail('overrides: invalid JSON');
    $env = array();
    foreach (file(need($o, 'env'), FILE_IGNORE_NEW_LINES) as $l) if (preg_match('/^(VERTEX_[A-Z_]+)=(.*)$/', $l, $m)) $env[$m[1]] = trim($m[2], "\"'");
    $sa = isset($env['VERTEX_SERVICE_ACCOUNT_JSON']) ? $env['VERTEX_SERVICE_ACCOUNT_JSON'] : '';
    $sa = is_file($sa) ? json_decode(file_get_contents($sa), true) : json_decode($sa, true);
    if (!$sa || empty($env['VERTEX_PROJECT_ID'])) fail('VERTEX_* settings not found');
    foreach ($todo as $code => $t) { // one product per call: the texts are long
        $prompt = "Translate the Ukrainian product texts of an online tool shop (INTERTOOL brand) into Russian.\n"
            . "Rules: keep brand names, article codes, numbers, units and sizes unchanged; keep every HTML tag and attribute exactly as it is\n"
            . "(translate only visible text and the alt attribute); use normal Russian trade terms; do not add, drop or reorder information.\n"
            . "Return JSON only: {\"name_ru\": ... (if 'name' is given), \"description_ru\": ... (if 'description' is given)}.\n\nInput:\n"
            . json_encode($t, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
        list($res, $model) = gemini($env, $sa, $prompt);
        if (!isset($ov[$code])) $ov[$code] = array();
        foreach (array('name' => 'name_ru', 'description' => 'description_ru') as $in => $k)
            if (isset($t[$in]) && !empty($res[$k])) $ov[$code][$k] = unescape_twice_encoded($res[$k]);
        $ov[$code]['note'] = "ru: Gemini translation of the site uk text ($model, " . date('Y-m-d') . '), not in the supplier ru feed';
        file_put_contents($ovf, json_encode($ov, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
        say("$code translated ($model)");
    }
}
function tag_seq($html) {
    preg_match_all('#<(/?)([a-z0-9]+)\b([^>]*)>#i', $html, $m, PREG_SET_ORDER);
    $out = array();
    foreach ($m as $t) { $attr = preg_replace('/\balt="[^"]*"/i', 'alt=""', trim($t[3])); $out[] = $t[1] . strtolower($t[2]) . ' ' . $attr; }
    return $out;
}
function numbers($s) {
    preg_match_all('/\d+(?:[.,]\d+)?/u', html_entity_decode(strip_tags($s), ENT_QUOTES, 'UTF-8'), $m);
    $n = $m[0]; sort($n, SORT_STRING); return $n;
}
function fx_check_translation($o) {
    $ov = json_decode(file_get_contents(need($o, 'overrides')), true);
    $src = json_decode(file_get_contents(need($o, 'source')), true);
    $bad = 0;
    foreach ($src as $code => $t) {
        if (!isset($ov[$code])) { say("$code: no translation"); $bad++; continue; }
        foreach (array('name' => 'name_ru', 'description' => 'description_ru') as $in => $k) {
            if (!isset($t[$in])) continue;
            $tr = isset($ov[$code][$k]) ? $ov[$code][$k] : '';
            $issues = array();
            if ($tr === '') $issues[] = 'empty';
            if (preg_match_all('/[іїєґІЇЄҐ]/u', strip_tags($tr), $mm)) $issues[] = 'ukrainian letters: ' . count($mm[0]);
            if (tag_seq($t[$in]) !== tag_seq($tr)) $issues[] = 'HTML tags differ (' . count(tag_seq($t[$in])) . ' vs ' . count(tag_seq($tr)) . ')';
            $a = numbers($t[$in]); $b = numbers($tr);
            if ($a !== $b) $issues[] = 'numbers differ: missing [' . implode(' ', array_diff($a, $b)) . '] extra [' . implode(' ', array_diff($b, $a)) . ']';
            $len = mb_strlen(strip_tags($t[$in])) ? round(mb_strlen(strip_tags($tr)) / mb_strlen(strip_tags($t[$in])), 2) : 0;
            say("$code $k: " . ($issues ? 'ISSUES: ' . implode('; ', $issues) : 'ok') . " (length ratio $len)");
            if ($issues) $bad++;
        }
    }
    say($bad ? "$bad text(s) with issues" : 'all translations pass the mechanical check');
}

// ---------------------------------------------------------------- apply / rollback

function fx_apply($o) {
    $payload_file = need($o, 'payload');
    $journal_file = need($o, 'journal');
    $dry = isset($o['dry-run']);
    if (!$dry && file_exists($journal_file)) fail("journal $journal_file already exists");
    $P = json_decode(file_get_contents($payload_file), true);
    if (!$P || empty($P['products'])) fail('empty payload');
    $m = db_connect(need($o, 'config'), false);
    say('DB=' . $m->db_name . ($dry ? ' (dry run, rolled back at the end)' : ''));
    $J = array('db' => $m->db_name, 'applied' => date('c'), 'payload' => $payload_file, 'items' => array());
    q($m, 'START TRANSACTION');
    try {
        foreach ($P['products'] as $p) {
            $pid = (int)$p['product_id']; $code = $p['code'];
            // guards
            $cur = rows($m, "SELECT p.upc, TRIM(p.sku) sku, p.status, p.price, p.manufacturer_id, p.date_modified, d.name, d.meta_title, d.meta_description, d.tag
                FROM oc_product p JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=" . LANG_UK . " WHERE p.product_id=$pid FOR UPDATE");
            if (!$cur) throw new RuntimeException("$pid not found");
            $c = $cur[0];
            if ($c['upc'] !== $p['upc'] || $c['sku'] !== '' || $c['status'] != 1) throw new RuntimeException("$pid: state changed (upc {$c['upc']}, sku '{$c['sku']}', status {$c['status']})");
            if ($c['name'] !== $p['expect_name_uk']) throw new RuntimeException("$pid: uk name is '{$c['name']}', expected '{$p['expect_name_uk']}'");
            if (rows($m, "SELECT 1 FROM oc_product_description WHERE product_id=$pid AND language_id=" . LANG_RU)) throw new RuntimeException("$pid: ru description already exists");
            if (rows($m, "SELECT 1 FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=" . LANG_RU)) throw new RuntimeException("$pid: ru keyword already exists");
            if (rows($m, "SELECT 1 FROM oc_product_special WHERE product_id=$pid")) throw new RuntimeException("$pid: specials already exist");
            $own_uk = rows($m, "SELECT keyword FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=" . LANG_UK);
            if (count($own_uk) != 1) throw new RuntimeException("$pid: expected one uk keyword");
            $own_uk = $own_uk[0]['keyword'];
            $moved_kw = $p['twin'] && !empty($p['twin']['keyword_ru']) ? $p['twin']['keyword_ru'] : null;
            if ($moved_kw !== null && $moved_kw !== $p['keyword_ru']) throw new RuntimeException("$pid: payload keyword mismatch");
            if ($moved_kw === null && $p['keyword_ru'] !== $own_uk && rows($m, 'SELECT 1 FROM oc_seo_url WHERE keyword=' . e($m, $p['keyword_ru']))) throw new RuntimeException("$pid: keyword {$p['keyword_ru']} taken");
            $twin = null;
            if ($p['twin']) {
                $tid = (int)$p['twin']['product_id'];
                $t = rows($m, "SELECT upc, TRIM(sku) sku, status, quantity FROM oc_product WHERE product_id=$tid FOR UPDATE");
                if (!$t) throw new RuntimeException("twin $tid not found");
                $twin = $t[0];
                if ($twin['sku'] !== $p['twin']['sku']) throw new RuntimeException("twin $tid: sku is '{$twin['sku']}', expected '{$p['twin']['sku']}'");
                if (!in_array($twin['upc'], array("INT-$code", "1INT-$code", "1-INT-$code"), true)) throw new RuntimeException("twin $tid: upc is '{$twin['upc']}'");
                if (rows($m, 'SELECT 1 FROM oc_product WHERE TRIM(sku)=' . e($m, '1' . $p['sku']))) throw new RuntimeException("sku 1{$p['sku']} already used");
                if (rows($m, 'SELECT 1 FROM oc_product WHERE product_id<>' . $tid . ' AND TRIM(sku)=' . e($m, $p['sku']))) throw new RuntimeException("sku {$p['sku']} used by another card");
                if ($moved_kw !== null && !rows($m, "SELECT 1 FROM oc_seo_url WHERE query='product_id=$tid' AND language_id=" . LANG_RU . " AND keyword=" . e($m, $moved_kw))) throw new RuntimeException("twin $tid: ru keyword is not $moved_kw");
            } else {
                if (rows($m, 'SELECT 1 FROM oc_product WHERE TRIM(sku)=' . e($m, $p['sku']))) throw new RuntimeException("$pid: sku {$p['sku']} already used, rebuild");
            }
            $item = array('product_id' => $pid, 'before' => $c, 'twin' => null);

            // the twin first, so its sku is free for the new card
            if ($p['twin']) {
                $new_upc = $twin['upc'] === "INT-$code" ? "1INT-$code" : $twin['upc'];
                q($m, "UPDATE oc_product SET status=0, sku=" . e($m, '1' . $p['sku']) . ", upc=" . e($m, $new_upc) . ", quantity=0, date_modified=NOW() WHERE product_id=$tid");
                $item['twin'] = array('product_id' => $tid, 'before' => $twin, 'seo_rows' => rows($m, "SELECT * FROM oc_seo_url WHERE query='product_id=$tid'"), 'redirect_ids' => array());
                q($m, "DELETE FROM oc_seo_url WHERE query='product_id=$tid'");
            }

            // the card
            $sku = $p['sku'];
            q($m, "UPDATE oc_product SET sku=" . e($m, $sku) . ", manufacturer_id=" . MANUFACTURER_ID . ", date_modified=NOW() WHERE product_id=$pid");
            $cat_uk = first_category($m, $pid, LANG_UK);
            $cat_ru = first_category($m, $pid, LANG_RU);
            if ($cat_ru === '') $cat_ru = $cat_uk;
            $nu = $p['name_uk'];
            q($m, "UPDATE oc_product_description SET name=" . e($m, $nu) . ", meta_title=" . e($m, meta_title($nu, $sku, LANG_UK)) . ",
                meta_description=" . e($m, meta_description($nu, $cat_uk, LANG_UK)) . ", tag=" . e($m, make_tags($nu, $cat_uk)) . "
                WHERE product_id=$pid AND language_id=" . LANG_UK);
            $nr = $p['name_ru'];
            q($m, "INSERT INTO oc_product_description SET product_id=$pid, language_id=" . LANG_RU . ", name=" . e($m, $nr) . ", featured='', fimage='', video1='',
                html_slick_listing='', html_product_right='', html_product_tab='', tab_title='', description=" . e($m, $p['description_ru']) . ",
                tag=" . e($m, make_tags($nr, $cat_ru)) . ", meta_title=" . e($m, meta_title($nr, $sku, LANG_RU)) . ",
                meta_description=" . e($m, meta_description($nr, $cat_ru, LANG_RU)) . ", meta_keyword='', custom_alt='', custom_h1='', custom_h2='',
                custom_imgtitle='', custom_title='', default_meta=0");
            q($m, "INSERT INTO oc_seo_url SET store_id=0, language_id=" . LANG_RU . ", query='product_id=$pid', keyword=" . e($m, $p['keyword_ru']));
            $special = round((float)$c['price'] * SPECIAL_RATIO, 2);
            foreach (explode(',', SPECIAL_CUSTOMER_GROUPS) as $cg)
                q($m, "INSERT INTO oc_product_special SET product_id=$pid, customer_group_id=" . (int)$cg . ", priority=0, price=" . sprintf('%.4F', $special) . ",
                    date_start='0000-00-00', date_end=" . e($m, $p['special_end']) . ", timer=0, product_special_group_id=" . SPECIAL_GROUP_ID);

            // twin keywords -> 301 to the card
            if ($p['twin']) {
                $target = array(LANG_UK => $own_uk, LANG_RU => $p['keyword_ru']);
                foreach ($item['twin']['seo_rows'] as $s) {
                    $lang = (int)$s['language_id'];
                    if ($moved_kw !== null && $lang == LANG_RU && $s['keyword'] === $moved_kw) continue; // moved to the card, no redirect
                    if ((int)$s['store_id'] !== 0 || !isset($target[$lang])) throw new RuntimeException("twin $tid: unexpected seo row store {$s['store_id']} lang $lang");
                    if (rows($m, 'SELECT 1 FROM oc_seo_url_generator_redirects WHERE store_id=0 AND seo_url_old=' . e($m, $s['keyword']))) throw new RuntimeException("redirect for {$s['keyword']} already exists");
                    q($m, "INSERT INTO oc_seo_url_generator_redirects SET store_id=0, language_id=$lang, seo_url_old=" . e($m, $s['keyword']) . ",
                        seo_url_actual=" . e($m, $target[$lang]) . ", query='product_id=$pid'");
                    $item['twin']['redirect_ids'][] = (int)$m->insert_id;
                }
            }
            $J['items'][] = $item;
            say("  $pid {$p['code']}: sku $sku, ru '" . mb_substr($nr, 0, 60) . "', special " . round($special * RATE) . ' UAH'
                . ($p['twin'] ? ", twin $tid disabled, sku 1$sku, upc {$twin['upc']} -> " . ($twin['upc'] === "INT-$code" ? "1INT-$code" : $twin['upc']) . ', ' . count($item['twin']['redirect_ids']) . ' keywords -> 301' . ($moved_kw !== null ? ", ru keyword $moved_kw moved" : '') : ''));
        }
        // verification inside the transaction
        $ids = array_column($P['products'], 'product_id');
        $in = implode(',', array_map('intval', $ids));
        $n = count($ids);
        $chk = rows($m, "SELECT (SELECT COUNT(*) FROM oc_product WHERE product_id IN ($in) AND TRIM(sku)<>'' AND manufacturer_id=" . MANUFACTURER_ID . ") p,
            (SELECT COUNT(*) FROM oc_product_description WHERE product_id IN ($in) AND language_id=" . LANG_RU . ") d,
            (SELECT COUNT(*) FROM oc_seo_url WHERE language_id=" . LANG_RU . " AND query IN ('product_id=" . implode("','product_id=", array_map('intval', $ids)) . "')) s,
            (SELECT COUNT(*) FROM oc_product_special WHERE product_id IN ($in)) sp")[0];
        say("verified: cards with sku+manufacturer={$chk['p']} ru descriptions={$chk['d']} ru keywords={$chk['s']} specials={$chk['sp']} (expected $n/$n/$n/" . 2 * $n . ')');
        if ($chk['p'] != $n || $chk['d'] != $n || $chk['s'] != $n || $chk['sp'] != 2 * $n) throw new RuntimeException('verification counts do not match');
        if ($dry) { q($m, 'ROLLBACK'); say('dry run: rolled back'); return; }
        if (file_put_contents($journal_file, json_encode($J, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE)) === false) throw new RuntimeException('cannot write journal');
        q($m, 'COMMIT');
        say("committed; journal $journal_file");
    } catch (Exception $ex) {
        q($m, 'ROLLBACK');
        fail('rolled back: ' . $ex->getMessage());
    }
}

function fx_rollback($o) {
    $J = json_decode(file_get_contents(need($o, 'journal')), true);
    if (!$J || empty($J['items'])) fail('bad journal');
    $m = db_connect(need($o, 'config'), false);
    if ($m->db_name !== $J['db']) fail("journal is for {$J['db']}, config points to {$m->db_name}");
    $dry = isset($o['dry-run']);
    q($m, 'START TRANSACTION');
    try {
        foreach (array_reverse($J['items']) as $it) {
            $pid = (int)$it['product_id']; $b = $it['before'];
            // the card first: it may hold the twin's ru keyword and sku
            q($m, "DELETE FROM oc_product_special WHERE product_id=$pid");
            q($m, "DELETE FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=" . LANG_RU);
            q($m, "DELETE FROM oc_product_description WHERE product_id=$pid AND language_id=" . LANG_RU);
            q($m, "UPDATE oc_product_description SET name=" . e($m, $b['name']) . ", meta_title=" . e($m, $b['meta_title']) . ", meta_description=" . e($m, $b['meta_description']) . ", tag=" . e($m, $b['tag']) . " WHERE product_id=$pid AND language_id=" . LANG_UK);
            q($m, "UPDATE oc_product SET sku='', manufacturer_id=" . (int)$b['manufacturer_id'] . " WHERE product_id=$pid");
            if ($it['twin']) {
                $t = $it['twin']; $tb = $t['before']; $tid = (int)$t['product_id'];
                foreach ($t['redirect_ids'] as $rid) q($m, 'DELETE FROM oc_seo_url_generator_redirects WHERE seo_url_id=' . (int)$rid);
                foreach ($t['seo_rows'] as $s) q($m, "INSERT INTO oc_seo_url SET seo_url_id=" . (int)$s['seo_url_id'] . ", store_id=" . (int)$s['store_id'] . ", language_id=" . (int)$s['language_id'] . ", query=" . e($m, $s['query']) . ", keyword=" . e($m, $s['keyword']));
                q($m, "UPDATE oc_product SET status=" . (int)$tb['status'] . ", sku=" . e($m, $tb['sku']) . ", upc=" . e($m, $tb['upc']) . ", quantity=" . (int)$tb['quantity'] . " WHERE product_id=$tid");
            }
            say("  $pid restored" . ($it['twin'] ? ", twin {$it['twin']['product_id']} restored" : ''));
        }
        if ($dry) { q($m, 'ROLLBACK'); say('dry run: rolled back'); return; }
        q($m, 'COMMIT');
        say('committed');
    } catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
}

$o = opts();
switch ($o['_cmd']) {
    case 'build': fx_build($o); break;
    case 'translate': fx_translate($o); break;
    case 'check-translation': fx_check_translation($o); break;
    case 'apply': fx_apply($o); break;
    case 'rollback': fx_rollback($o); break;
    default: fail('command: build | translate | check-translation | apply | rollback');
}
