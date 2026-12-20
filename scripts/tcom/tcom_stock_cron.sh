#!/bin/bash
# Technocom stock on a site: fetch from the supplier, then write (Vadym 2026-12-20, prod: 06:30 full, 11/14/17:00 low).
#   tcom_stock_cron.sh full|low <config.php> [base, default save/tcom]
# full = every EMT card, low = only codes the supplier shows with 0-2 bars. Cards of <base>/prod/hold_ids.txt are never set
# to 0 (Vadym's decision). Any failure = a letter to the managers.
set -u -o pipefail
cd "$(dirname "$0")/../.." || exit 1
MODE="${1:-}"; CONFIG="${2:-}"; BASE="${3:-save/tcom}"; PHP=/usr/local/lsws/lsphp74/bin/php
case "$MODE" in full) ARGS=();; low) ARGS=(--low);; *) echo "usage: $0 full|low <config.php> [base]"; exit 2;; esac
say() { echo "$(date '+%F %T') [$MODE] $*"; }
OUT=$(mktemp) || exit 1
trap 'rm -f "$OUT"' EXIT
letter() { "$PHP" scripts/lib/fail_mail.php --config="$CONFIG" --task=tcom --log="$OUT"; }
stop() { say "ERROR: $*" | tee -a "$OUT"; letter; exit 1; }
say "start"
python3 -I scripts/tcom/tcom_stock_fetch.py --base="$BASE" 2>&1 | tee -a "$OUT" || stop "the supplier sites were not read, nothing written"
"$PHP" scripts/tcom/tcom_stock_sync.php apply --config="$CONFIG" --base="$BASE" --hold="$BASE/prod/hold_ids.txt" ${ARGS[@]+"${ARGS[@]}"} 2>&1 | tee -a "$OUT" || stop "the stock was not written"
grep -qF 'ERROR' "$OUT" && letter
say "done"
