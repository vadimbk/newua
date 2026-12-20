#!/bin/bash
# Write the reviewed word plan on one site and prove it: check the plan -> apply -> repeat must be 0 -> purge the changed cards and the categories -> live pages.
# The plan must be built from a fresh dump of the same site (desc_plan.py). Usage: desc_step.sh <ls|prod> [pages to check, default 60]; CHECK=mix_diff.py for mix_plan.py
cd "$(dirname "$0")" || exit 1; S=$1; N=${2:-60}; P=/usr/local/lsws/lsphp74/bin/php; O=data/desc_words
case $S in ls|prod) ;; *) echo "usage: desc_step.sh <ls|prod> [pages]"; exit 2;; esac
stop() { echo "STOP $S: $1"; exit 1; }
python3 "${CHECK:-desc_check.py}" "$S" > $O/check_"$S".txt || { cat $O/check_"$S".txt; stop "plan check"; }
$P desc_apply.php "$S" --apply | tee $O/apply_"$S".txt; [ "${PIPESTATUS[0]}" = 0 ] || stop apply
$P desc_apply.php "$S" > $O/repeat_"$S".txt || stop repeat
cat $O/repeat_"$S".txt; grep -q "^$S: to write 0, already done $(python3 -c "import json;print(len(json.load(open('$O/plan_$S.json'))))"), changed by somebody else 0 " $O/repeat_"$S".txt || stop "repeat is not clean"
bash data/lsclear.sh "$S"; echo "category cache entries purged: $(grep -c '/cache/' data/cat_lsc.txt)"
ONLY=1 LIVE_FILE=desc_words/live_"$S".json ./purge_check.sh "$S" "$N" | tee $O/live_"$S".txt
r=$(grep -oP 'live ok \K\d+ of \d+' $O/live_"$S".txt); [ -n "$r" ] && [ "${r% of *}" = "${r#* of }" ] || stop "live check"
echo "$S done"
