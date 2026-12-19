#!/bin/bash
# Condense raw fact answers (src/*.txt) into src/facts.tsv through free Spark (qwen4).
# Usage: ./condense_facts.sh <article_dir>   -> prints only line count + size.
# Read src/facts.tsv instead of src/*.txt; raw files only via grep -n.
D=${1:?article dir}; S=/var/www/ls.radio-shop.com.ua/tools/ask_spark.py
OUT=$D/src/facts.tsv; TMP=$D/src/.cf; mkdir -p $TMP; rm -f $TMP/*
Q='Give at most 6 key facts from this text that carry a number, a limit or a rule usable in a consumer article. Skip facts that only name a standard, a table or a test condition. One line per fact, max 220 chars: claim | value | source URL | exact quote (max 100 chars). Use only what the text says. If there are none, output exactly: NOT_FOUND. No intro, no markdown, no code block.'
ls $D/src/*.txt | grep -v facts | xargs -P4 -I{} sh -c 'python3 '$S' -f "{}" "'"$Q"'" --no-think -m 700 > '$TMP'/$(basename {}) 2>&1'
: > $OUT
for f in $TMP/*.txt; do echo "## $(basename $f .txt)" >> $OUT; grep -v '^\s*$' $f | grep -v '^\[spark' | head -6 | cut -c1-260 >> $OUT; done
echo "facts.tsv: $(grep -vc '^##' $OUT) lines, $(wc -c < $OUT) bytes, NOT_FOUND in: $(grep -l NOT_FOUND $TMP/*.txt 2>/dev/null | xargs -r -n1 basename | tr '\n' ' ')"
