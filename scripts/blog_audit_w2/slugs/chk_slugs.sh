#!/bin/bash
# chk_slugs.sh ls|prod - old blog URLs of 51/275 give one 301 hop to the new URL; new URLs 200 with the new H1
S=$1; if [ $S = ls ]; then B="https://127.0.0.1:4443"; H=(-k -H "Host: ls.radio-shop.com.ua"); else B="https://radio-shop.com.ua"; H=(); fi
for p in "/remont-pitalnika-protsessora-materinskoj-platy /remont-tsepi-pitaniya-protsessora-materinskoj-platy" \
         "/uk/remont-zhyvylnyka-procesora-materynskoyi-platy /uk/remont-kola-zhyvlennia-protsesora-materynskoi-platy" \
         "/uk/remont-pitalnika-protsessora-materinskoj-platy /uk/remont-kola-zhyvlennia-protsesora-materynskoi-platy" \
         "/uk/yak-vibrati-akumulyator-dlya-invertora-z-12-na-220-volt /uk/yak-vybraty-akumuliator-dlia-invertora-z-12-na-220-volt"; do
  set -- $p; r=$(curl -s "${H[@]}" -o /dev/null -w "%{http_code} %{redirect_url}" "$B$1"); case "$r" in "301 "*"$2") echo "OK  $1";; *) echo "BAD $1 -> $r";; esac
  printf "    new %s %s\n" "$(curl -s "${H[@]}" -o /dev/null -w "%{http_code}" "$B$2")" "$(curl -s "${H[@]}" "$B$2" | grep -o '<h1[^>]*>[^<]*' | sed 's/<[^>]*>//' | head -1)"; done
