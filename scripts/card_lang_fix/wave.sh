#!/bin/bash
# One write wave: assemble -> ls (apply, repeat = 0, live check) -> prod (same). Production is touched only when every staging check passed.
cd "$(dirname "$0")" || exit 1; P=/usr/local/lsws/lsphp74/bin/php
python3 assemble.py || exit 1
for S in ls prod; do
  $P apply.php $S --apply > data/wave_$S.txt 2>&1 || { tail -5 data/wave_$S.txt; echo "STOP $S apply"; exit 1; }
  grep -v '^  skip' data/wave_$S.txt; grep '^  skip' data/wave_$S.txt | head -25
  $P apply.php $S > data/rep_$S.txt || exit 1
  grep -q "^$S: to update 0 fields" data/rep_$S.txt || { head -1 data/rep_$S.txt; echo "STOP $S repeat is not 0"; exit 1; }
  ./purge_check.sh $S 40 | tee data/live_$S.txt
  [ "$(grep -oP 'live ok \K\d+' data/live_$S.txt)" = "$(grep -oP 'live ok \d+ of \K\d+' data/live_$S.txt)" ] || { echo "STOP $S live check"; exit 1; }
done
