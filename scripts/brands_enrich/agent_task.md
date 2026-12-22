# Task for one content agent (batch folder given in the message)

Keep every helper script and temporary file inside your batch folder: other agents run at the same time.
Do not write to any database, do not touch other files.

1. Read the rules: /var/www/ls.radio-shop.com.ua/scripts/brands_enrich/rules.md. Follow every rule.
2. Read <batch>/jobs.json COMPLETELY (several Read calls with offset/limit; or print one job at a time with python3).
   For every job read the whole `features` text of the page: spec lines and package lists are often at its end.
3. Write the answer for every job exactly once, in key order. Save them in parts: <batch>/ans_01.json, ans_02.json, ...
   at most 6 jobs per file; each file is a JSON object {"<pid>": {"attrs": [...], "del_ids": [...], "kit_ru": [...], "kit_uk": [...],
   "text_ru": "...", "text_uk": "...", "conflicts": [...]}}. Write each file with python3 (json.dump(..., ensure_ascii=False)).
4. Merge: python3 -c "import json,glob; d={}; [d.update(json.load(open(f))) for f in sorted(glob.glob('<batch>/ans_[0-9]*.json'))]; j=json.load(open('<batch>/jobs.json')); m=[k for k in j if k not in d]; json.dump(d, open('<batch>/answers.json','w'), ensure_ascii=False, indent=1); print(len(d), 'answers, missing', len(m))"
   If something is missing, write only the missing jobs (new part file), merge again.
5. Never rewrite or "improve" an answer already written; no second pass.
Reply with one line: the batch folder, the number of answers, missing count, number of cards with conflicts.
