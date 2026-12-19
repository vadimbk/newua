<?php
// Shared helpers of the UK machine-translation cleanup (2026-12-19).
const TD_RE = '#(<td\b[^>]*>)(.*?)(</td>)#su';
// Cell inner HTML split into leading tags/space, text, trailing tags/space; plain = the middle part holds no tag.
function td_split($inner) {
  preg_match('#^((?:\s|&nbsp;|<[^>]+>)*)(.*?)((?:\s|&nbsp;|<[^>]+>)*)$#su', $inner, $m);
  return [$m[1], $m[2], $m[3], strpos($m[2], '<') === false];
}
function norm($s) { return trim(preg_replace('/\s+/u', ' ', str_replace("\xC2\xA0", ' ', html_entity_decode(strip_tags($s), ENT_QUOTES, 'UTF-8')))); }
// List of [normalized text, plain] for every <td> of a rendered description.
function td_list($html) { preg_match_all(TD_RE, $html, $m); return array_map(fn($c) => [norm($c), td_split($c)[3]], $m[2]); }
function tsv1($s) { return str_replace(["\t", "\n", "\r"], ' ', $s); }
