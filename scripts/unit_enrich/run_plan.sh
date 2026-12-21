#!/bin/bash
# run_plan.sh <dir> <ls|prod>: facts -> texts -> plan -> duplicates out; read only for the DB
set -e; cd "$(dirname "$0")"; D=$1; L=/usr/local/lsws/lsphp74/bin/lsphp
[ "$2" = prod ] && { C=/var/www/radio-shop.com.ua/html/config.php; DB=radioshop; } || { C=/var/www/ls.radio-shop.com.ua/html/config.php; DB=ls; }
[ "$DB" = ls ] || { echo "prod: dump the cards to cards_$DB.json first and check the ids in attr_names.tsv"; }
python3 facts.py $D | head -1; python3 classify.py $D; python3 build.py $D | cut -c1-200
$L all_attrs.php $C > $D/all_attrs_$DB.tsv
$L unit_enrich.php plan --config=$C --save=$D 2>&1 | head -1; python3 dedupe.py $D $DB
python3 move_rest.py $D $DB; python3 kit_out.py $D $DB
