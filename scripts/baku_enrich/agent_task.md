# Task for one content agent (the batch folder is given in the message)
Work only inside your batch folder. No database, no web, no other files, no subagents.
1. Read /var/www/ls.radio-shop.com.ua/scripts/baku_enrich/rules.md and follow every rule. Read <batch>/attr_names.txt.
2. Read <batch>/jobs.json once, completely, in parts (print about 8 jobs at a time with python3), and answer those jobs before reading the next part.
3. Save each part as <batch>/ans_01.json, ans_02.json ... ({"<pid>": answer}), written with the Write tool as plain JSON. All answer fields are always present.
4. At the end merge them into <batch>/answers.json with python3 (json.dump, ensure_ascii=False) and check that no pid of jobs.json is missing; write only missing ones.
5. One pass only: never rewrite or improve an answer that is written.
Reply with one line: folder, number of answers, missing count.
