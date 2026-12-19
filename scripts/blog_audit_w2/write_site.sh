#!/bin/bash
# Write an article to one site: text+meta, product block, related products - in that order,
# unfiltered output, stops on the first error. Without --apply: dry-run on BOTH sites.
# Usage: ./write_site.sh NNN            (dry-run ls + prod)
#        ./write_site.sh NNN ls --apply (then the same with prod)
# aNNN/deploy_NNN.json carries "block": [pid,...] and "related": [pid,...] next to "id"/"langs".
set -e
ID=${1:?id}; W=$(cd "$(dirname "$0")" && pwd); J=$W/a$ID/deploy_$ID.json
P=/usr/local/lsws/lsphp74/bin/php; S=/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216
BL=$(python3 -c "import json;print(','.join(map(str,json.load(open('$J')).get('block',[]))))")
RL=$(python3 -c "import json;print(','.join(map(str,json.load(open('$J')).get('related',[]))))")
one() { # site flag
  case $1 in ls) R=/var/www/ls.radio-shop.com.ua;; prod) R=/var/www/radio-shop.com.ua;; *) echo "bad site"; exit 1;; esac
  echo "===== $1 text+meta $2"; $P $S/deploy_article.php $R/html/config.php $J $R/save $2
  if [ -n "$BL" ]; then echo "===== $1 product block $2"; $P $S/set_product_block.php $R/html/config.php $ID $BL $R/save $2; fi
  if [ -n "$RL" ]; then echo "===== $1 related $2"; $P $S/set_related_products.php $R/html/config.php $ID $RL $R/save $2; fi
}
if [ "$3" = "--apply" ]; then one "$2" --apply; else one ls ""; one prod ""; fi
