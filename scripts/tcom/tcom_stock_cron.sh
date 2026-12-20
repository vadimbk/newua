#!/bin/bash
# Technocom stock on a site: fetch from the supplier, then write (Vadym 2026-12-20, prod: 06:30 full, 11/14/17:00 low).
#   tcom_stock_cron.sh full|low <config.php> [base, default save/tcom]
# full = every EMT card, low = only codes the supplier shows with 0-2 bars. Nothing is written when the fetch fails.
# No numeric limits (Vadym 2026-12-20: no limits without grounds). Instead the managers get a letter: when the update did
# not go through, and when goods ran out or came back (tcom_stock_mail.php).
# One run at a time. Cards of <base>/prod/hold_ids.txt are never set to 0.
set -u -o pipefail
cd "$(dirname "$0")/../.." || exit 1
MODE="${1:-}"; CONFIG="${2:-}"; BASE="${3:-save/tcom}"; PHP=/usr/local/lsws/lsphp74/bin/php; HOLD="$BASE/prod/hold_ids.txt"
say() { echo "$(date '+%F %T') [$MODE] $*"; }
case "$MODE" in full) ARGS=();; low) ARGS=(--low);; *) echo "usage: $0 full|low <config.php> [base]"; exit 2;; esac
[ -r "$CONFIG" ] || { say "ERROR: no config $CONFIG"; exit 2; }
OUT=$(mktemp) || exit 1
trap 'rm -f "$OUT"' EXIT
stop() { say "ERROR: $*" | tee -a "$OUT"; "$PHP" scripts/tcom/tcom_stock_mail.php fail --config="$CONFIG" --log="$OUT" || say "ERROR: the letter was not sent"; exit 1; }
say "start"
[ -s "$HOLD" ] || stop "$HOLD is missing, nothing written"
exec 9>"$BASE/stock/cron.lock" || stop "cannot open the lock file"
flock -n 9 || stop "the previous run is still working, this one is skipped"
python3 -I scripts/tcom/tcom_stock_fetch.py --base="$BASE" 2>&1 9>&- | tee -a "$OUT" || stop "fetch failed, nothing written"
"$PHP" scripts/tcom/tcom_stock_sync.php apply --config="$CONFIG" --base="$BASE" --hold="$HOLD" ${ARGS[@]+"${ARGS[@]}"} 2>&1 | tee -a "$OUT" || stop "write refused or failed"
REPORT=$(sed -n 's/^report: //p' "$OUT" | tail -1)
WARN=$(grep -F 'WARNING' "$OUT" | head -1)
"$PHP" scripts/tcom/tcom_stock_mail.php ok --config="$CONFIG" --report="$REPORT" ${WARN:+--warn="$WARN"} || say "ERROR: the letter was not sent"
say "done"
