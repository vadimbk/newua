#!/bin/bash
# Send tr/tr_in_*.txt to AI Studio one by one. Waits while any other job (another session) uses the shared tab.
# An answer whose ids do not match the prompt is dropped and re-sent (max 3 tries). Resumable: finished files are skipped.
cd "$(dirname "$0")/tr" || exit 1
busy() { pgrep -f '[a]istudio_translate.py|[u]k_check.py|[b]rowser_panel.py|[l]lmcheck.py|[s]econd_opinion.py|[c]hatplayground' > /dev/null; }
for f in ${1:-tr_in_*.txt}; do
  o="${f/tr_in_/tr_raw_}"; [ -s "$o" ] && continue
  for try in 1 2 3; do
    while busy; do sleep 5; done
    python3 /var/www/ls.radio-shop.com.ua/tools/aistudio_translate.py "$f" | grep -v '^done'
    [ -s "$o" ] && { python3 ../accept.py "$PWD/$o"; [ $? -eq 3 ] || break; mv "$o" "$o.bad$try"; }
  done
done
echo queue done
