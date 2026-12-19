#!/bin/bash
# Re-sends every prompt file without a valid answer, up to 4 passes. An answer whose ids do not match its prompt
# (another session's chat read by mistake) is moved to aistudio/bad/ and the file is sent again.
cd "$(dirname "$0")"
valid() { /usr/local/lsws/lsphp74/bin/php -r '
  $p=$argv[1]; $in=[]; foreach (file($p, FILE_IGNORE_NEW_LINES) as $l) if (preg_match("/^(\d+)\t/", $l, $m)) $in[$m[1]]=1;
  $a=[]; if (is_file("$p.out.txt")) foreach (file("$p.out.txt", FILE_IGNORE_NEW_LINES) as $l) if (preg_match("/^(\d+)\t/", $l, $m)) $a[$m[1]]=1;
  exit($in && !array_diff_key($in,$a) && !array_diff_key($a,$in) ? 0 : 1);' "$1"; }
for pass in 1 2 3 4; do
  todo=(); for f in aistudio/td_p??.txt aistudio/attr_p??.txt; do valid "$f" && continue
    [ -f "$f.out.txt" ] && mv "$f.out.txt" "aistudio/bad/$(basename $f).out.$(date +%H%M%S).txt"; todo+=("$f"); done
  echo "pass $pass: ${#todo[@]} files"; [ ${#todo[@]} -eq 0 ] && break
  python3 ../../tools/aistudio_translate.py "${todo[@]}" 2>&1 | cut -c1-120
done
