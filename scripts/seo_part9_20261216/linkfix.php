<?php
// Replace or unlink broken internal links in description texts using a TSV map (href, n, lang, target|UNLINK, ...).
// Usage: lsphp74 linkfix.php <config.php> <map.tsv> [--apply]
$cfg = $argv[1]; $mapFile = $argv[2]; $apply = in_array('--apply', $argv, true);
require $cfg;
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
echo "DB: ", DB_DATABASE, $apply ? " APPLY\n" : " DRY RUN\n";
$norm = function ($h) {
  $h = html_entity_decode(html_entity_decode(trim($h), ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8');
  $h = str_replace('&amp;', '&', $h);
  return preg_replace('~^(https?:)?//(www\.)?(ls\.)?radio-shop\.com\.ua~i', '', $h);
};
$map = [];
foreach (file($mapFile) as $line) {
  $c = explode("\t", rtrim($line, "\n"));
  if (count($c) < 4) continue;
  $map[$norm($c[0])] = $c[3];
}
$tables = [
  ['oc_category_description',        ['category_id', 'language_id']],
  ['oc_oct_blogarticle_description', ['blogarticle_id', 'language_id']],
  ['oc_information_description',     ['information_id', 'language_id']],
  ['oc_product_description',         ['product_id', 'language_id']],
];
$tot = ['rows' => 0, 'replaced' => 0, 'unlinked' => 0, 'skipped' => 0];
if ($apply) $db->begin_transaction();
try {
  foreach ($tables as [$t, $pk]) {
    $r = $db->query("select {$pk[0]} a, {$pk[1]} b, description from $t where description like '%href%'");
    while ($row = $r->fetch_assoc()) {
      $orig = $row['description'];
      $escaped = strpos($orig, '&lt;') !== false && strpos($orig, '<a') === false;
      $html = $escaped ? htmlspecialchars_decode($orig, ENT_QUOTES) : $orig;
      if ($escaped && htmlspecialchars($html, ENT_QUOTES, 'UTF-8', false) !== $orig && htmlspecialchars($html, ENT_QUOTES, 'UTF-8') !== $orig) {
        // roundtrip not exact: only proceed if this row actually contains a mapped link, then report and skip
        $hasHit = false;
        if (preg_match_all('~<a\b[^>]*href\s*=\s*["\']([^"\']+)["\']~i', $html, $mm)) foreach ($mm[1] as $hh) if (isset($map[$norm($hh)])) $hasHit = true;
        if ($hasHit) { $tot['skipped']++; echo "SKIP roundtrip $t {$row['a']}/{$row['b']}\n"; }
        continue;
      }
      $cnt = ['r' => 0, 'u' => 0];
      $new = preg_replace_callback('~<a\b([^>]*?)href\s*=\s*(["\'])([^"\']+)\2([^>]*)>(.*?)</a>~is', function ($m) use ($map, $norm, &$cnt) {
        $k = $norm($m[3]);
        if (!isset($map[$k])) return $m[0];
        if ($map[$k] === 'UNLINK') { $cnt['u']++; return $m[5]; }
        $cnt['r']++;
        return '<a' . $m[1] . 'href=' . $m[2] . $map[$k] . $m[2] . $m[4] . '>' . $m[5] . '</a>';
      }, $html);
      if (!$cnt['r'] && !$cnt['u']) continue;
      $store = $escaped ? htmlspecialchars($new, ENT_QUOTES, 'UTF-8', false) : $new;
      $tot['rows']++; $tot['replaced'] += $cnt['r']; $tot['unlinked'] += $cnt['u'];
      if ($apply) {
        $st = $db->prepare("update $t set description=? where {$pk[0]}=? and {$pk[1]}=?");
        $st->bind_param('sii', $store, $row['a'], $row['b']); $st->execute();
        if ($st->affected_rows !== 1) throw new RuntimeException("update failed $t {$row['a']}/{$row['b']}");
      }
    }
  }
  if ($apply) { $db->commit(); echo "COMMIT\n"; }
} catch (Throwable $e) { if ($apply) $db->rollback(); echo "ROLLBACK: ", $e->getMessage(), "\n"; exit(1); }
print_r($tot);
