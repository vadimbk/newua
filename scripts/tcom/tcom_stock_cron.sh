#!/bin/bash
# Technocom stock on a site: fetch from the supplier, then write (Vadym 2026-12-20, prod: 06:30 full, 11/14/17:00 low).
#   tcom_stock_cron.sh full|low <config.php> [base, default save/tcom]
# full = every EMT card, low = only codes the supplier shows with 0-2 bars. Nothing is written when the fetch fails:
# stock.tsv must be younger than one hour. One run at a time. Cards of <base>/prod/hold_ids.txt are never set to 0.
set -u
cd "$(dirname "$0")/../.." || exit 1
MODE="${1:-}"; CONFIG="${2:-}"; BASE="${3:-save/tcom}"; PHP=/usr/local/lsws/lsphp74/bin/php; HOLD="$BASE/prod/hold_ids.txt"
say() { echo "$(date '+%F %T') [$MODE] $*"; }
case "$MODE" in full) ARGS=(--max-zero=100);; low) ARGS=(--low --max-zero=60);; *) echo "usage: $0 full|low <config.php> [base]"; exit 2;; esac
[ -r "$CONFIG" ] || { say "ERROR: no config $CONFIG"; exit 2; }
[ -s "$HOLD" ] || { say "ERROR: $HOLD is missing, nothing written"; exit 2; }
exec 9>"$BASE/stock/cron.lock" || exit 1
flock -n 9 || { say "another run is still working, skipped"; exit 0; }
say "start"
python3 -I scripts/tcom/tcom_stock_fetch.py --base="$BASE" 9>&- || { say "ERROR: fetch failed, nothing written"; exit 1; }
"$PHP" scripts/tcom/tcom_stock_sync.php apply --config="$CONFIG" --base="$BASE" --max-age-hours=1 --hold="$HOLD" "${ARGS[@]}" || { say "ERROR: write refused or failed"; exit 1; }
find "$BASE/runs" -maxdepth 1 -type d -name 'stock_*' -mtime +45 -exec rm -r {} + 
say "done"
