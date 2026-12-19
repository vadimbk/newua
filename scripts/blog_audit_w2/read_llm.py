#!/usr/bin/env python3
"""Print the useful part of llmcheck output (check_1.txt) within the 8 KB Bash limit.

Usage: python3 read_llm.py aNNN/check_1.txt [part]
  part 1 (default): status line of every model + Grok/Gemini answers (first lines) + ChatGPT factual section start
  part 2: the rest of the ChatGPT factual section
"""
import re, sys

path = sys.argv[1]
part = int(sys.argv[2]) if len(sys.argv) > 2 else 1
FACT = "Фактическ"   # "Faktichesk" (Russian header word)
TRUE = "Верно"                            # "Verno" (ChatGPT table filler)

lines = open(path, encoding="utf-8").read().split("\n")
blocks, cur = [], None
for ln in lines:
    m = re.match(r"^\[(AISTUDIO|CHATGPT|GROK)[^\]]*\]", ln)
    if m:
        cur = [m.group(1), ln, []]
        blocks.append(cur)
    elif cur:
        cur[2].append(ln)

for name, head, body in blocks:
    body = [b for b in body if b.strip() and not b.startswith("=" * 20)]
    if part == 1:
        print(head[:120], "| lines:", len(body))
    if name == "CHATGPT":
        flat = "|".join(b.strip() for b in body if b.strip() != TRUE)
        i = flat.find(FACT, flat.find(FACT) + 1) if flat.count(FACT) > 1 else flat.find(FACT)
        i = max(i, 0)
        print(flat[i:i + 2600] if part == 1 else flat[i + 2600:i + 7400])
    elif part == 1:
        for b in body[:14]:
            print(b[:300])
    if part == 1:
        print("-" * 40)
