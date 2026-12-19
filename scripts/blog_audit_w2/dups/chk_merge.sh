#!/bin/bash
# chk_merge.sh ls|prod - donor URLs give one 301 hop to the survivor; survivor pages 200 with merged content
S=$1; if [ $S = ls ]; then B="https://127.0.0.1:4443"; H=(-k -H "Host: ls.radio-shop.com.ua"); else B="https://radio-shop.com.ua"; H=(); fi
c() { curl -s "${H[@]}" -o /dev/null -w "%{http_code} %{redirect_url}" "$B$1"; }
for p in "/osveshhenie-garazha-prodolzhenie /osveshhenie-garazha" "/uk/osvitlennya-garazha-prodovzhennya /uk/osvitlennya-garazha" "/uk/osveshhenie-garazha-prodolzhenie /uk/osvitlennya-garazha" \
         "/kak-proverit-kondensator-multimetrom-ne-vypaivaya-ego-iz-platy /kak-proverit-kondensator-multimetrom" "/uk/yak-pereviriti-kondensator-multimetrom-ne-vipayuyuchi-yogo-z-plati /uk/yak-pereviryty-kondensator-multymetrom" \
         "/luchshie-tokoizmeritelnye-kleshchi-kak-vybrat /kak-vybrat-luchshie-tokoizmeritelnye-kleshchi" "/uk/naykrashchi-strumovimiryuvalni-klishchi-yak-vibrati /uk/yak-obraty-najkrashchi-strumovymiryuvalni-klishchi" \
         "/kak-vybrat-lazernyj-dalnomer /vidy-lazernyh-dalnomerov" "/uk/yak-vybraty-lazernyi-dalekomir /uk/vydy-lazernykh-dalnomiriv"; do
  set -- $p; r=$(c $1); case "$r" in "301 "*"$2") echo "OK  $1";; *) echo "BAD $1 -> $r";; esac; done
for p in "/osveshhenie-garazha Как рассчитать нужную мощность" "/uk/osvitlennya-garazha Як розрахувати" "/kak-proverit-kondensator-multimetrom Таблица признаков" "/uk/yak-pereviryty-kondensator-multymetrom Таблиця ознак" "/kak-vybrat-luchshie-tokoizmeritelnye-kleshchi Электрик измеряет ток" "/uk/yak-obraty-najkrashchi-strumovymiryuvalni-klishchi Електрик вимірює струм" "/vidy-lazernyh-dalnomerov <h3>Фазовые" "/uk/vydy-lazernykh-dalnomiriv <h3>Фазові"; do
  u=${p%% *}; m=${p#* }; n=$(curl -s "${H[@]}" "$B$u" | grep -c "$m"); echo "page $u marker=$n"; done
