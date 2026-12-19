#!/bin/bash
# Pick products for an article through free Spark; prints at most 15 lines.
# Usage: ./shortlist.sh <candidates.txt (id|qty|date|name per line)> "<article topic + outage use>"
F=${1:?candidates}; T=${2:?topic}
python3 /var/www/ls.radio-shop.com.ua/tools/ask_spark.py -f "$F" "Article topic: $T. From the product list above pick up to 12 products that fit the topic best (prefer in stock, qty>0). Output one line each: id | name | why (max 10 words). No intro, no markdown." --no-think -m 1200 2>&1 | grep -v '^\s*$' | head -15 | cut -c1-200
