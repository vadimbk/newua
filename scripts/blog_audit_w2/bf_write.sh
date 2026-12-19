#!/bin/bash
# bf_write.sh <site ls|prod> [--apply] ID... - write aNNN/bf/new_L.html (only languages that differ from bf/prod/cur_L.html)
set -e
S=$1; shift; A=""; [ "$1" = "--apply" ] && { A=--apply; shift; }
P=/usr/local/lsws/lsphp74/bin/php; W=$(cd "$(dirname "$0")" && pwd)
case $S in ls) R=/var/www/ls.radio-shop.com.ua;; prod) R=/var/www/radio-shop.com.ua;; *) echo bad site; exit 1;; esac
for id in "$@"; do for l in 2 3; do
  cmp -s $W/a$id/bf/new_$l.html $W/a$id/bf/prod/cur_$l.html && continue
  echo "== $S $id $l"; $P $W/a235/set_desc_one.php $R/html/config.php $id $l $W/a$id/bf/new_$l.html $R/save $A
done; done
