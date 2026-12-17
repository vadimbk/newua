<?php
// Bring blog article markup to the style of article 346 without touching the wording.
// Usage: lsphp74 normalize.php <config.php> [--ids=1,2,3] [--show=ID/LANG] [--apply]
// - links: own-domain absolute -> relative, index.php?route=... -> SEO URL, dead admin link unwrapped
// - images: local src without ?_t, width/height from the file (or the smaller intended width), alt, loading=lazy,
//   max-width style; base64 images saved to image/catalog/blog/legacy/; WordPress figure/link wrappers removed
//   (linked original used when it is at most 1400 px wide), figcaption kept as a paragraph
// - tables: 346 inline styles and scroll wrapper; header row and row headers detected
// - cleanup: span/font/u/div unwrapped (art-products marker kept), style/class attributes dropped, empty blocks removed,
//   b->strong, i->em, h1->h2, h4-h6->h3, bare top-level text grouped into <p>
// - typography: typographic quotes -> ", dashes -> -, ellipsis -> ..., NBSP and zero-width chars -> plain
require __DIR__ . '/lib.php';
$cfg = $argv[1]; $apply = in_array('--apply', $argv, true);
$ids = null; $show = null;
foreach ($argv as $a) {
  if (strpos($a, '--ids=') === 0) $ids = array_map('intval', explode(',', substr($a, 6)));
  if (strpos($a, '--show=') === 0) $show = substr($a, 7);
}
$db = blog_db($cfg);
define('IMG', dirname($cfg) . '/image/');

$kw = [];
$r = $db->query("select query, language_id, keyword from oc_seo_url where store_id=0");
while ($x = $r->fetch_row()) $kw[$x[0]][$x[1]] = $x[2];
$names = [];
$r = $db->query("select blogarticle_id, language_id, name from oc_oct_blogarticle_description");
while ($x = $r->fetch_row()) $names[$x[0]][$x[1]] = html_entity_decode($x[2], ENT_QUOTES, 'UTF-8');

const S_WRAP = 'overflow-x:auto;-webkit-overflow-scrolling:touch;margin:18px 0 26px;border:1px solid #dfe6d6;border-radius:10px;';
const S_TABLE = 'width:100%;min-width:560px;border-collapse:collapse;font-size:14px;line-height:1.5;color:#212529;margin:0;';
const S_TH_COL = 'background:#eef7e1;color:#2a3a14;font-weight:600;text-align:left;vertical-align:bottom;padding:12px 14px;border-bottom:2px solid #71be00;';
const S_TH_ROW = 'font-weight:600;text-align:left;vertical-align:top;padding:11px 14px;border-top:1px solid #e8ede4;color:#2a3a14;';
const S_TD = 'vertical-align:top;padding:11px 14px;border-top:1px solid #e8ede4;';
const S_TR_ALT = 'background:#fafcf7;';
const S_IMG = 'max-width:100%;height:auto;';

function typo($s) {
  static $map = null;
  if ($map === null) $map = [
    "\u{00AB}" => '"', "\u{00BB}" => '"', "\u{201E}" => '"', "\u{201C}" => '"', "\u{201D}" => '"', "\u{201F}" => '"', "\u{2033}" => '"',
    "\u{2018}" => "'", "\u{2019}" => "'", "\u{201A}" => "'", "\u{02BC}" => "'",
    "\u{2014}" => '-', "\u{2013}" => '-', "\u{2012}" => '-', "\u{2015}" => '-', "\u{2212}" => '-',
    "\u{2026}" => '...', "\u{00A0}" => ' ', "\u{202F}" => ' ', "\u{2009}" => ' ',
    "\u{200B}" => '', "\u{200C}" => '', "\u{200D}" => '', "\u{FEFF}" => '', "\u{00AD}" => '',
  ];
  return strtr($s, $map);
}
function text_of($n) { return trim(preg_replace('~\s+~u', ' ', typo($n->textContent))); }
function unwrap($n) { $p = $n->parentNode; while ($n->firstChild) $p->insertBefore($n->firstChild, $n); $p->removeChild($n); }
function rename_el($doc, $n, $tag) {
  $e = $doc->createElement($tag);
  foreach (iterator_to_array($n->attributes ?? []) as $a) $e->setAttribute($a->name, $a->value);
  while ($n->firstChild) $e->appendChild($n->firstChild);
  $n->parentNode->replaceChild($e, $n); return $e;
}
function els($root, $tag) { return iterator_to_array($root->getElementsByTagName($tag)); }
function is_empty_block($n) {
  if ($n->getElementsByTagName('img')->length || $n->getElementsByTagName('iframe')->length || $n->getElementsByTagName('table')->length) return false;
  if ($n instanceof DOMElement && $n->getAttribute('class') === 'art-products') return false;
  foreach (els($n, 'div') as $d) if ($d->getAttribute('class') === 'art-products') return false;
  return text_of($n) === '';
}
function local_path($src) {
  $p = preg_replace('~^https?://(www\.)?(ls\.)?radio-shop\.com\.ua~i', '', $src);
  $p = preg_replace('~[?#].*$~', '', $p);
  if (strpos($p, '/image/') !== 0) return null;
  return rawurldecode(substr($p, 7));
}
// Own-domain URL -> relative; index.php?route=... -> SEO URL for the row language; null = unwrap the link.
function fix_href($href, $lang, $kw) {
  $h = trim(str_replace('&amp;', '&', $href));
  if ($h === '' || $h === '#') return null;
  if (!preg_match('~^(https?:)?//(www\.)?(ls\.)?radio-shop\.com\.ua(?=/|$|\?)~i', $h) && !preg_match('~^/~', $h)) return $href;
  $h = preg_replace('~^(https?:)?//(www\.)?(ls\.)?radio-shop\.com\.ua~i', '', $h);
  if ($h === '') $h = '/';
  if (preg_match('~^/admin\b~', $h)) return null;
  if ($h === '/ru' || $h === '/ru/') $h = '/';
  if (preg_match('~^/(uk/)?index\.php\?(.*)$~', $h, $m)) {
    parse_str($m[2], $q); $route = $q['route'] ?? '';
    $pre = $lang == 3 ? '/uk/' : '/';
    $key = null;
    if ($route === 'product/product' && isset($q['product_id'])) $key = 'product_id=' . (int)$q['product_id'];
    elseif ($route === 'octemplates/blog/oct_blogarticle' && isset($q['blogarticle_id'])) $key = 'blogarticle_id=' . (int)$q['blogarticle_id'];
    elseif ($route === 'product/category' && isset($q['path'])) { $parts = explode('_', $q['path']); $key = 'category_id=' . (int)end($parts); }
    elseif ($route === 'product/search' && isset($q['search'])) return $pre . 'search?search=' . rawurlencode($q['search']);
    elseif ($route === 'common/home' || $route === '') return $lang == 3 ? '/uk' : '/';
    if ($key && isset($kw[$key][$lang])) return $pre . $kw[$key][$lang];
    if ($key && isset($kw[$key][2]) && $lang == 2) return '/' . $kw[$key][2];
    return $h;
  }
  return $h;
}

$report = []; $warn = [];
$fn = function ($html, $id, $lang) use ($kw, $names, &$report, &$warn, $show) {
  $doc = new DOMDocument('1.0', 'UTF-8');
  libxml_use_internal_errors(true);
  $doc->loadHTML('<?xml encoding="UTF-8"?><html><body><div id="__root">' . $html . '</div></body></html>', LIBXML_NOBLANKS * 0);
  libxml_clear_errors();
  $root = $doc->getElementById('__root');
  $c = ['links' => 0, 'unlinked' => 0, 'img' => 0, 'img_removed' => 0, 'tables' => 0];

  // 1. drop junk elements
  foreach (['script', 'style', 'colgroup', 'col', 'meta', 'link'] as $t) foreach (els($root, $t) as $n) $n->parentNode->removeChild($n);
  $xp = new DOMXPath($doc);
  foreach (iterator_to_array($xp->query('.//*[contains(@class,"gtx-trans")]', $root)) as $n) if ($n->parentNode) $n->parentNode->removeChild($n);
  foreach ($xp->query('.//comment()', $root) as $n) $n->parentNode->removeChild($n);

  // 2. WordPress figures: <a href=original><img></a> -> original image; figcaption kept as text only if it adds something
  foreach (els($root, 'figure') as $f) {
    foreach (els($f, 'figcaption') as $cap) {
      $img = $f->getElementsByTagName('img')->item(0);
      $capText = text_of($cap); $alt = $img ? text_of_attr($img->getAttribute('alt')) : '';
      if ($capText === '') $cap->parentNode->removeChild($cap);
      else { $p = rename_el($doc, $cap, 'p'); $f->parentNode->insertBefore($p, $f->nextSibling); }
    }
    unwrap($f);
  }
  foreach (els($root, 'a') as $a) {
    $imgs = $a->getElementsByTagName('img');
    if ($imgs->length === 1 && text_of($a) === '') {
      $big = local_path($a->getAttribute('href'));
      if ($big !== null && preg_match('~\.(jpe?g|png|gif|webp)$~i', $big) && is_file(IMG . $big) && ($bs = @getimagesize(IMG . $big)) && $bs[0] <= 1400) $imgs->item(0)->setAttribute('src', '/image/' . str_replace('%2F', '/', rawurlencode($big)));
      if ($big !== null) unwrap($a);
    }
  }

  // 3. tag renames and unwraps
  foreach (['b' => 'strong', 'i' => 'em', 'h1' => 'h2', 'h4' => 'h3', 'h5' => 'h3', 'h6' => 'h3'] as $from => $to) foreach (els($root, $from) as $n) rename_el($doc, $n, $to);
  // a heading that only holds an image is an image paragraph
  foreach (['h2', 'h3'] as $t) foreach (els($root, $t) as $n) if (text_of($n) === '' && $n->getElementsByTagName('img')->length) rename_el($doc, $n, 'p');
  foreach (['span', 'font', 'u', 'center', 'section', 'article'] as $t) foreach (els($root, $t) as $n) unwrap($n);
  foreach (els($root, 'div') as $n) {
    if ($n->getAttribute('class') === 'art-products') { while ($n->firstChild) $n->removeChild($n->firstChild); continue; }
    if (strpos($n->getAttribute('style'), 'overflow-x:auto') === 0 && $n->getElementsByTagName('table')->length) continue;
    unwrap($n);
  }

  // 4. links
  foreach (els($root, 'a') as $a) {
    $old = $a->getAttribute('href');
    $new = fix_href($old, $lang, $kw);
    if ($new === null) { unwrap($a); $c['unlinked']++; continue; }
    $ext = (bool)preg_match('~^(https?:)?//~i', $new);
    foreach (iterator_to_array($a->attributes) as $at) if (!in_array($at->name, $ext ? ['href', 'target', 'rel'] : ['href'], true)) $a->removeAttribute($at->name);
    if ($new !== $old) { $a->setAttribute('href', $new); $c['links']++; }
  }

  // 5. images
  $lastHead = '';
  $walker = function ($node) use (&$walker, &$lastHead, $doc, $id, $lang, $names, &$c, &$warn) {
    foreach (iterator_to_array($node->childNodes) as $n) {
      if (!($n instanceof DOMElement)) continue;
      if (in_array($n->tagName, ['h2', 'h3'], true)) { $lastHead = text_of($n); continue; }
      if ($n->tagName !== 'img') { $walker($n); continue; }
      $src = trim($n->getAttribute('src'));
      if (preg_match('~^data:image/(jpe?g|png|gif|webp);base64,(.+)$~is', $src, $m)) {
        $bin = base64_decode(preg_replace('~\s+~', '', $m[2])); $ext = strtolower($m[1]) === 'jpeg' ? 'jpg' : strtolower($m[1]);
        $rel = 'catalog/blog/legacy/' . $id . '-' . substr(md5($bin), 0, 8) . '.' . $ext;
        if (!is_file(IMG . $rel)) { file_put_contents(IMG . $rel, $bin); @chmod(IMG . $rel, 0644); }
        $src = '/image/' . $rel;
      }
      $src = str_replace('/image/data/soldering%20equip/', '/image/catalog/product/soldering-equip/', $src);
      $lp = local_path($src);
      if ($lp === null && !preg_match('~^(https?:)?//~i', $src)) { $n->parentNode->removeChild($n); $c['img_removed']++; $warn[] = "$id/$lang removed img with bad src: " . substr($src, 0, 60); continue; }
      $alt = text_of_attr($n->getAttribute('alt'));
      if ($alt === '' || preg_match('~^[a-z0-9_.\-]+$~i', $alt)) {
        $ctx = ''; $par = $n->parentNode;
        if ($par instanceof DOMElement && in_array($par->tagName, ['li', 'p', 'td'], true)) { $ctx = text_of($par); if (preg_match('~^(.{10,110}?)[.!?:](\s|$)~u', $ctx, $mm)) $ctx = $mm[1]; elseif (mb_strlen($ctx) > 110) $ctx = ''; }
        $alt = $ctx !== '' ? $ctx : ($lastHead !== '' ? $lastHead : typo($names[$id][$lang] ?? ''));
      }
      // intended display width: style width or width attribute, when smaller than the file
      $want = 0;
      if (preg_match('~(?:^|;)\s*width\s*:\s*(\d+)px~i', $n->getAttribute('style'), $mm)) $want = (int)$mm[1];
      elseif (preg_match('~^\d+$~', $n->getAttribute('width'))) $want = (int)$n->getAttribute('width');
      foreach (iterator_to_array($n->attributes) as $at) $n->removeAttribute($at->name);
      if ($lp !== null) {
        $src = '/image/' . implode('/', array_map('rawurlencode', explode('/', $lp)));
        $n->setAttribute('src', $src);
        $n->setAttribute('alt', $alt);
        $sz = is_file(IMG . $lp) ? @getimagesize(IMG . $lp) : false;
        if ($sz) {
          $w = $sz[0]; $h = $sz[1];
          if ($want > 0 && $want < $w) { $h = (int)round($h * $want / $w); $w = $want; }
          $n->setAttribute('width', (string)$w); $n->setAttribute('height', (string)$h);
        }
        else $warn[] = "$id/$lang image file missing: $lp";
      } else { $n->setAttribute('src', $src); $n->setAttribute('alt', $alt); }
      $n->setAttribute('loading', 'lazy');
      $n->setAttribute('style', S_IMG);
      $c['img']++;
    }
  };
  $walker($root);

  // 6. tables
  foreach (els($root, 'table') as $t) {
    $c['tables']++;
    $hasImg = $t->getElementsByTagName('img')->length > 0;
    foreach (['thead', 'tbody', 'tfoot'] as $sec) foreach (els($t, $sec) as $s) unwrap($s);
    $rows = []; foreach (iterator_to_array($t->childNodes) as $ch) if ($ch instanceof DOMElement && $ch->tagName === 'tr') $rows[] = $ch; else $t->removeChild($ch);
    $cells = function ($tr) { $o = []; foreach ($tr->childNodes as $x) if ($x instanceof DOMElement && in_array($x->tagName, ['td', 'th'], true)) $o[] = $x; return $o; };
    $ncols = 0; foreach ($rows as $tr) { $w = 0; foreach ($cells($tr) as $cl) $w += max(1, (int)$cl->getAttribute('colspan')); $ncols = max($ncols, $w); }
    // header row?
    $head = false;
    if ($rows) {
      $fc = $cells($rows[0]); $allTh = true; $allStrong = true; $short = true;
      foreach ($fc as $cl) {
        if ($cl->tagName !== 'th') $allTh = false;
        $st = $cl->getElementsByTagName('strong'); if (!$st->length || text_of($st->item(0)) !== text_of($cl)) $allStrong = false;
        if (mb_strlen(text_of($cl)) > 40 || preg_match('~\d~u', text_of($cl)) && text_of($cl) !== '№') $short = false;
        if ($cl->getElementsByTagName('img')->length) { $allTh = $allStrong = $short = false; }
      }
      $head = !$hasImg && count($rows) > 1 && ($allTh || $allStrong || $short);
    }
    // row headers: first column mostly non-numeric text
    $rowHead = false;
    if (!$hasImg && $ncols >= 2) {
      $txt = 0; $tot = 0;
      foreach (array_slice($rows, $head ? 1 : 0) as $tr) { $fc = $cells($tr); if (count($fc) < 2) continue; $tot++; $f0 = $fc[0]; $blk = $f0->getElementsByTagName('ul')->length + $f0->getElementsByTagName('ol')->length + $f0->getElementsByTagName('table')->length + max(0, $f0->getElementsByTagName('p')->length - 1); if (!$blk && mb_strlen(text_of($f0)) <= 60 && !preg_match('~^[\d\s.,%+\-~()]*$~u', text_of($f0))) $txt++; }
      $rowHead = $tot > 0 && $txt / $tot >= 0.8;
    }
    $newRows = []; $alt = false;
    foreach ($rows as $i => $tr) {
      foreach (iterator_to_array($tr->attributes) as $at) $tr->removeAttribute($at->name);
      $fc = $cells($tr);
      $span = (count($fc) === 1 && $ncols > 1);
      foreach ($fc as $j => $cl) {
        // cell content: drop wrapping <p> and, in header cells, <strong>
        $ps = []; foreach ($cl->childNodes as $x) if ($x instanceof DOMElement && $x->tagName === 'p') $ps[] = $x;
        if (count($ps) === 1) unwrap($ps[0]);
        $isHeadCell = ($head && $i === 0) || $span;
        $isRowHead = !$isHeadCell && $rowHead && $j === 0;
        if ($isHeadCell || $isRowHead) foreach (els($cl, 'strong') as $s) unwrap($s);
        $keep = []; foreach (['colspan', 'rowspan'] as $k) if ($cl->hasAttribute($k) && (int)$cl->getAttribute($k) > 1) $keep[$k] = $cl->getAttribute($k);
        $tag = ($isHeadCell || $isRowHead) ? 'th' : 'td';
        if ($cl->tagName !== $tag) $cl = rename_el($doc, $cl, $tag);
        foreach (iterator_to_array($cl->attributes) as $at) $cl->removeAttribute($at->name);
        foreach ($keep as $k => $v) $cl->setAttribute($k, $v);
        if ($isHeadCell) { $cl->setAttribute('scope', $span ? 'colgroup' : 'col'); $cl->setAttribute('style', S_TH_COL); }
        elseif ($isRowHead) { $cl->setAttribute('scope', 'row'); $cl->setAttribute('style', S_TH_ROW); }
        else $cl->setAttribute('style', S_TD);
      }
      if (!($head && $i === 0) && !$span) { if ($alt) $tr->setAttribute('style', S_TR_ALT); $alt = !$alt; }
      if ($span) $alt = false;
    }
    foreach (iterator_to_array($t->attributes) as $at) $t->removeAttribute($at->name);
    $t->setAttribute('style', S_TABLE);
    foreach ($rows as $tr) $t->removeChild($tr);
    if ($head) { $th = $doc->createElement('thead'); $th->appendChild($rows[0]); $t->appendChild($th); }
    $tb = $doc->createElement('tbody'); foreach (array_slice($rows, $head ? 1 : 0) as $tr) $tb->appendChild($tr); $t->appendChild($tb);
    // scroll wrapper at top level
    $p = $t->parentNode;
    if (!($p instanceof DOMElement && $p->tagName === 'div' && strpos($p->getAttribute('style'), 'overflow-x:auto') === 0)) {
      $w = $doc->createElement('div'); $w->setAttribute('style', S_WRAP);
      $anchor = $t; while ($anchor->parentNode && $anchor->parentNode !== $root) $anchor = $anchor->parentNode;
      if ($anchor === $t) { $root->replaceChild($w, $t); }
      else { $root->insertBefore($w, $anchor->nextSibling); }
      $w->appendChild($t);
    }
  }

  // 7. attributes on everything else
  foreach ($xp->query('.//*', $root) as $n) {
    $t = $n->tagName;
    if (in_array($t, ['a', 'img', 'td', 'th', 'table', 'tr'], true)) continue;
    if ($t === 'div' && ($n->getAttribute('class') === 'art-products' || strpos($n->getAttribute('style'), 'overflow-x:auto') === 0)) continue;
    if ($t === 'iframe') { $n->removeAttribute('style'); $n->setAttribute('style', 'max-width:100%;'); continue; }
    if ($t === 'ol' && $n->hasAttribute('start')) { $s = $n->getAttribute('start'); foreach (iterator_to_array($n->attributes) as $at) $n->removeAttribute($at->name); $n->setAttribute('start', $s); continue; }
    foreach (iterator_to_array($n->attributes) as $at) if ($at->name !== 'id') $n->removeAttribute($at->name);
  }

  // 8. typography in text and alt (merge adjacent text nodes first, so double spaces left by unwrapping are seen)
  $root->normalize();
  foreach ($xp->query('.//text()', $root) as $tn) $tn->nodeValue = preg_replace('~ {2,}~', ' ', typo($tn->nodeValue));
  foreach (els($root, 'img') as $im) $im->setAttribute('alt', text_of_attr($im->getAttribute('alt')));

  // 9. <br> cleanup and empty blocks
  foreach (els($root, 'br') as $br) {
    $prev = $br->previousSibling; while ($prev && $prev->nodeType === XML_TEXT_NODE && trim($prev->nodeValue) === '') $prev = $prev->previousSibling;
    if ($prev instanceof DOMElement && $prev->tagName === 'br') { $br->parentNode->removeChild($br); continue; }
  }
  foreach (['p', 'li', 'td', 'th', 'h2', 'h3', 'strong', 'em'] as $t) foreach (els($root, $t) as $n) {
    foreach (['firstChild' => 'nextSibling', 'lastChild' => 'previousSibling'] as $end => $dir) {
      $x = $n->$end;
      while ($x && (($x->nodeType === XML_TEXT_NODE && trim($x->nodeValue) === '') || ($x instanceof DOMElement && $x->tagName === 'br'))) { $nx = $x->$dir; $n->removeChild($x); $x = $nx; }
    }
  }
  foreach (['strong', 'em', 'a'] as $t) foreach (els($root, $t) as $n) if ($n->parentNode && text_of($n) === '' && !$n->getElementsByTagName('img')->length) unwrap($n);
  foreach (['p', 'h2', 'h3', 'li', 'ul', 'ol', 'blockquote'] as $t) foreach (els($root, $t) as $n) if ($n->parentNode && is_empty_block($n)) $n->parentNode->removeChild($n);

  // 10. top level: group stray inline content into <p>, one image per <p>
  $block = ['p', 'h2', 'h3', 'ul', 'ol', 'div', 'table', 'blockquote', 'hr', 'iframe', 'figure'];
  $out = []; $buf = [];
  $flush = function () use (&$buf, &$out, $doc) {
    while ($buf && ($buf[0]->nodeType === XML_TEXT_NODE && trim($buf[0]->nodeValue) === '' || $buf[0] instanceof DOMElement && $buf[0]->tagName === 'br')) array_shift($buf);
    while ($buf && (end($buf)->nodeType === XML_TEXT_NODE && trim(end($buf)->nodeValue) === '' || end($buf) instanceof DOMElement && end($buf)->tagName === 'br')) array_pop($buf);
    if ($buf) { $p = $doc->createElement('p'); foreach ($buf as $x) $p->appendChild($x); $out[] = $p; }
    $buf = [];
  };
  foreach (iterator_to_array($root->childNodes) as $n) {
    $root->removeChild($n);
    if ($n instanceof DOMElement && in_array($n->tagName, $block, true)) { $flush(); $out[] = $n; continue; }
    if ($n instanceof DOMElement && $n->tagName === 'br' && $buf && end($buf) instanceof DOMElement && end($buf)->tagName === 'br') { array_pop($buf); $flush(); continue; }
    if ($n->nodeType === XML_TEXT_NODE && !$buf && trim($n->nodeValue) === '') continue;
    $buf[] = $n;
  }
  $flush();
  // trim text at the edges of top-level blocks
  $parts = [];
  foreach ($out as $n) {
    if ($n instanceof DOMElement && in_array($n->tagName, ['p', 'h2', 'h3'], true)) {
      if ($n->firstChild && $n->firstChild->nodeType === XML_TEXT_NODE) $n->firstChild->nodeValue = ltrim($n->firstChild->nodeValue);
      if ($n->lastChild && $n->lastChild->nodeType === XML_TEXT_NODE) $n->lastChild->nodeValue = rtrim($n->lastChild->nodeValue);
    }
    $parts[] = trim($doc->saveHTML($n));
  }
  $res = implode("\n", array_filter($parts, 'strlen'));
  $res = preg_replace('~<div class="art-products"></div>~', '<div class="art-products"></div>', $res);
  $plain = function ($h) { return trim(preg_replace('~\s+~u', ' ', typo(html_entity_decode(strip_tags(preg_replace('~<(script|style)\b.*?</\1>|<!--.*?-->~si', ' ', preg_replace('~<[^>]+>~', ' $0', $h))), ENT_QUOTES, 'UTF-8')))); };
  $a = preg_replace('~\s+([,.;:!?)])~u', '$1', $plain($html)); $b = preg_replace('~\s+([,.;:!?)])~u', '$1', $plain($res));
  $a = preg_replace('~\s+~u', '', $a); $b = preg_replace('~\s+~u', '', $b);
  if ($a !== $b) { $i = 0; $l = min(strlen($a), strlen($b)); while ($i < $l && $a[$i] === $b[$i]) $i++; $warn[] = "$id/$lang TEXT DIFF at $i: [" . mb_strcut($a, max(0, $i - 40), 120) . "] vs [" . mb_strcut($b, max(0, $i - 40), 120) . "]"; $c['textdiff'] = 1; }
  if ($res !== $html && getenv("SHOWCHG")) echo "CHG $id/$lang\n";
  $report["$id/$lang"] = $c;
  if ($show === "$id/$lang") { echo "===== BEFORE =====\n$html\n===== AFTER =====\n$res\n"; }
  return $res;
};
function text_of_attr($s) { return trim(preg_replace('~\s+~u', ' ', typo(html_entity_decode($s, ENT_QUOTES, 'UTF-8')))); }

$where = "blogarticle_id in (select blogarticle_id from oc_oct_blogarticle where status=1)" . ($ids ? " and blogarticle_id in (" . implode(',', $ids) . ")" : '');
$st = blog_rewrite($db, $fn, $apply, $where);
$sum = []; foreach ($report as $c) foreach ($c as $k => $v) $sum[$k] = ($sum[$k] ?? 0) + $v;
echo $apply ? "APPLIED\n" : "DRY RUN\n"; print_r($st); print_r($sum);
foreach (array_unique($warn) as $w) echo "WARN: $w\n";
