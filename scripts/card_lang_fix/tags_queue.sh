#!/bin/bash
# Send tr/tr_in_<prefix>_*.txt to AI Studio one by one; waits while another job uses the shared tab. Resumable.
# Stops at once when every account is at its rate limit (exit 4): no retries, the owner decides when to start again.
# Usage: tags_queue.sh [prefix, default tags]
cd "$(dirname "$0")/tr" || exit 1
busy() { pgrep -f '[a]istudio_translate.py|[u]k_check.py|[b]rowser_panel.py|[l]lmcheck.py|[s]econd_opinion.py|[c]hatplayground' > /dev/null; }
for f in tr_in_"${1:-tags}"_*.txt; do
  o="${f/tr_in_/tr_raw_}"; [ -s "$o" ] && continue
  for try in 1 2; do
    while busy; do sleep 3; done
    log=$(python3 ../../../tools/aistudio_translate.py "$f" 2>&1); echo "$log" | grep -v '^done'
    if grep -q 'rate limit on all accounts' <<< "$log"; then echo "STOPPED: all accounts are at the limit"; exit 4; fi
    [ -s "$o" ] || { echo "STOPPED: no answer for $f"; exit 5; }
    python3 ../tags_accept.py "$PWD/$o" && break; mv "$o" "$o.bad$try"
  done
done
echo queue done
