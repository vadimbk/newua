<?php
// Shared helpers for blog description rewrites. The storefront renders html_entity_decode(description, ENT_QUOTES),
// and the stored rows mix several escaping styles. So every transform works on that rendered HTML, and a changed
// row is stored as htmlspecialchars(ENT_QUOTES), which decodes back to exactly the new HTML (checked per row).
function blog_db($cfg) {
  require $cfg;
  $db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
  return $db;
}
function blog_render($orig) { return html_entity_decode($orig, ENT_QUOTES, 'UTF-8'); }
function blog_store($html) {
  $s = htmlspecialchars($html, ENT_QUOTES, 'UTF-8', true);
  if (html_entity_decode($s, ENT_QUOTES, 'UTF-8') !== $html) throw new RuntimeException('store round-trip failed');
  return $s;
}
// Applies $fn(html, id, lang) to every description row; $fn returns new html. Writes only changed rows.
function blog_rewrite($db, $fn, $apply, $where = '1') {
  $st = ['rows' => 0, 'changed' => 0];
  $r = $db->query("select blogarticle_id id, language_id l, description from oc_oct_blogarticle_description where $where order by 1,2");
  $upd = $db->prepare("update oc_oct_blogarticle_description set description=? where blogarticle_id=? and language_id=?");
  if ($apply) $db->begin_transaction();
  try {
    while ($x = $r->fetch_assoc()) {
      $st['rows']++;
      $html = blog_render($x['description']);
      $new = $fn($html, (int)$x['id'], (int)$x['l']);
      if ($new === $html) continue;
      $st['changed']++;
      $s = blog_store($new);
      if ($apply) {
        $upd->bind_param('sii', $s, $x['id'], $x['l']); $upd->execute();
        if ($upd->affected_rows !== 1) throw new RuntimeException("update failed {$x['id']}/{$x['l']}");
      }
    }
    if ($apply) $db->commit();
  } catch (Throwable $e) { if ($apply) $db->rollback(); fwrite(STDERR, "ROLLBACK: " . $e->getMessage() . "\n"); exit(1); }
  return $st;
}
