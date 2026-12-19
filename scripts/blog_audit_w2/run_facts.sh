#!/bin/bash
# Run all fact questions of an article through free ask_web in parallel, then condense via Spark.
# Usage: ./run_facts.sh aNNN   (launch with run_in_background; prints only the condense summary)
# aNNN/facts.q: one question per line, fields separated by " || ":
#   name || url1 url2 (or -) || query1 ;; query2 (or -) || question text
D=${1:?article dir}; T=/var/www/ls.radio-shop.com.ua/tools; cd "$(dirname "$0")"
while IFS= read -r line; do
  [ -z "$line" ] && continue; case "$line" in \#*) continue;; esac
  name=$(echo "$line" | awk -F' [|][|] ' '{print $1}'); urls=$(echo "$line" | awk -F' [|][|] ' '{print $2}')
  qs=$(echo "$line" | awk -F' [|][|] ' '{print $3}'); q=$(echo "$line" | awk -F' [|][|] ' '{print $4}')
  args=()
  [ "$urls" != "-" ] && for u in $urls; do args+=(--url "$u"); done
  if [ "$qs" != "-" ]; then IFS=$'\n'; for x in $(echo "$qs" | sed 's/ ;; /\n/g'); do args+=(--query "$x"); done; unset IFS; fi
  python3 $T/ask_web.py "${args[@]}" "$q Quote verbatim, give source URLs. Short English answer." -o $D/src/$name.txt > $D/src/$name.log 2>&1 &
done < $D/facts.q
wait
./condense_facts.sh $D
echo ALLDONE
