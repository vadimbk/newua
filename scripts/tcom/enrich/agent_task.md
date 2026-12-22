# Task for one text-writing agent (batch folder given in the message)

Keep every helper script and temporary file inside your batch folder: other agents run at the same time and share the scratchpad.

1. Read the rules: /var/www/ls.radio-shop.com.ua/scripts/tcom/enrich/prompt.md. Follow every rule.
2. Read <batch>/jobs.txt COMPLETELY (the same jobs as jobs.json, wrapped so that nothing is cut; job key = the text after "JOB: ") (every line; use several Read calls with offset/limit, never stop at the first part of a text):
   jobs.json holds the same as JSON: key = job key, value = facts of one series (cards listed in "cards"). Facts that are only at the end of a source text count too.
3. Write the answer for every job exactly once, in key order. Save them in parts: <batch>/texts_01.json, texts_02.json, ...
   at most 15 jobs per file; each file is a JSON object {"<job key exactly as in jobs.json>": {"ru": "...", "uk": "...", "use_ru": "...", "use_uk": "..."}}.
   Write each file with python3 (json.dump(..., ensure_ascii=False)) so that quotes are escaped correctly.
4. Merge: python3 -c "import json,glob; d={}; [d.update(json.load(open(f))) for f in sorted(glob.glob('<batch>/texts_[0-9]*.json'))]; j=json.load(open('<batch>/jobs.json')); m=[k for k in j if k not in d]; json.dump(d, open('<batch>/texts.json','w'), ensure_ascii=False); print(len(d), 'answers, missing', len(m))"
   If something is missing, write only the missing jobs (new part file), merge again.
5. No numbers or codes from the characteristics list in ru/uk (battery type, sizes, ranges): the table shows them. Standards (IEC, ISO, DIN) are fine.
6. Never rewrite or "improve" an answer already written; no second pass.
Reply with one line: the batch folder, the number of answers, missing count.
