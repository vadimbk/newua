#!/bin/bash
# dump_attr_tables.sh <site_root> <tag> - gzip dump of oc_attribute, oc_attribute_description, oc_product_attribute into <site_root>/save
set -euo pipefail
R=$1; T=$2
eval "$(/usr/local/lsws/lsphp74/bin/php -r 'include $argv[1]; printf("H=%s; U=%s; P=%s; D=%s; PT=%s", escapeshellarg(DB_HOSTNAME), escapeshellarg(DB_USERNAME), escapeshellarg(DB_PASSWORD), escapeshellarg(DB_DATABASE), escapeshellarg(defined("DB_PORT")?DB_PORT:3306));' "$R/html/config.php")"
F="$R/save/attr_tables_before_${T}_$(date +%Y%m%d_%H%M%S).sql.gz"
MYSQL_PWD="$P" mysqldump -h "$H" -P "$PT" -u "$U" --single-transaction --skip-lock-tables "$D" oc_attribute oc_attribute_description oc_product_attribute | gzip > "$F"
zcat "$F" | tail -1 | grep -q 'Dump completed' && echo "dump $F"
