#!/bin/bash
# Purge only the LSCache entries of the changed cards and check live pages. Usage: purge_check.sh <ls|prod> [pages to check]
# Ids come from data/out.json plus data/attr_ids.txt (optional).
cd "$(dirname "$0")" || exit 1
S=$1; N=${2:-40}; P=/usr/local/lsws/lsphp74/bin/php; W=../blog_audit_w2/cards
case $S in ls) R=/var/www/ls.radio-shop.com.ua; H=ls.radio-shop.com.ua; B=https://127.0.0.1:4443;; prod) R=/var/www/radio-shop.com.ua; H=radio-shop.com.ua; B=https://127.0.0.1;; *) exit 1;; esac
# LIVE_FILE=<name>.json ONLY=1 limits the purge to the cards of that file
python3 -c "
import json,os
only=os.environ.get('ONLY'); s={k.split('/')[0] for k in json.load(open('data/'+(os.environ['LIVE_FILE'] if only else 'out.json')))}
if not only and os.path.exists('data/attr_ids.txt'): s|=set(open('data/attr_ids.txt').read().split())
open('data/purge_ids.txt','w').write('\n'.join(sorted(s,key=int))+'\n')"
$P $W/a93/paths.php $R/html/config.php data/purge_ids.txt > data/paths_$S.txt
$P lsc_by_url.php $R/cache data/paths_$S.txt > data/lsc_$S.txt
grep "^$R/cache/" data/lsc_$S.txt | tr '\n' '\0' | xargs -0 -r rm -f --
echo "$S paths $(wc -l < data/paths_$S.txt) purged $(wc -l < data/lsc_$S.txt)"
python3 live.py $S $B $H $N
