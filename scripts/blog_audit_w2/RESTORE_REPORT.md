# w2 restore report (2026-12-18)

Source: Claude Code session transcripts (JSONL) in /var/www/.claude/projects/-var-www-ls-radio-shop-com-ua/
(sessions 447e22cc 2026-12-16 .. 2058d044 2026-12-18 11:56). Method: every Write/Edit/Bash tool call that
carried a result was replayed in timestamp order inside an isolated sandbox (user+mount+net namespace,
/var/www read-only, tmpfs /tmp), so heredocs, cp/mv/sed -i and python snippets behaved exactly as in the
original shell. Not replayed: calls with no recorded tool_result (harness duplicates of an executed call).
Two identical KB.md appends issued 0.3 s apart (424de220, 08:46:03) raced in the original shell and gave ONE
copy; KB.md was therefore patched in place (see below), not overwritten.

No hardcoded /tmp/claude-33/... paths were found in any restored file: ZERO path replacements were needed.
`cd "$(dirname "$0")"` logic untouched. No git commit made.

## Status per file (top level of w2)

EXACT = every replayed modification applied cleanly and no unreplayed modification is known.
Cross-check column: how the content was verified independently.

| File | Status | Source / cross-check |
|---|---|---|
| KB.md | EXACT | Write f58e368b 08:11 + appends 424de220 08:46, 91a71799 08:58/09:04 (a169 lines), 34bb827a, 2058d044 10:22 (a337). Header line numbers [3,14,19,32,41,49,58,69,88] equal the real `grep -n '^## '` output at 10:22; header positions at 08:46/09:20 equal real outputs after removing the race duplicate. Patched in place: added 5 missing a169 lines (LED strips, UA norms LED gear, LED strip PSUs, uk_pipe.sh background trap, corrector 'блоку' trap), no existing line touched, no duplicate added. |
| prep_article.py | EXACT | Write d3f3f8e0 12-18 00:13 + 3 sed -i, all applied |
| run_facts.sh | EXACT | heredoc d3f3f8e0 00:13; `head -30` output at 424de220 08:26 identical |
| condense_facts.sh | EXACT | heredoc + 1 edit d3f3f8e0 00:07-00:08 |
| shortlist.sh | EXACT | heredoc d3f3f8e0 00:07 |
| check_article.py | EXACT | Write + 2 sed -i d3f3f8e0 00:14 |
| write_site.sh | EXACT | heredoc d3f3f8e0 00:13; `head -12` matches transcript |
| llmcheck.py | EXACT | cp from repo scripts/seo_part9_20261216/llmcheck.py (0e7efeb1 03:58); no edits to the w2 copy found; byte-identical to repo file |
| prompt_check.txt | EXACT | cp from seo9 tools_local + sed -i (03:58); original `cat` output (0e7efeb1 03:57) equals file after that sed |
| prompt_translate.txt | EXACT | cp from seo9 tools_local; `cat` output (0e7efeb1 03:57) identical |
| read_llm.py | EXACT | Write f58e368b 08:12 (literal Cyrillic variant = executed one) + python edit |
| read_ais.py | EXACT | Write 240eafd3 18:36 |
| uk_check.py | EXACT | cp from seo9 tools_local; identical to repo seo_part9 copy |
| core_check.py | EXACT | heredoc 0e7efeb1 04:56 + edits (4 versions) |
| struct_cmp.py | EXACT | heredoc ea31851a 07:06 |
| stylepack.py | EXACT | heredoc 0e7efeb1 05:06 |
| tr_pairs.py | EXACT | heredoc ea31851a 07:02 |
| h2md.py | EXACT | heredoc 0e7efeb1 05:10; head output matches |
| kwic.py | EXACT | heredoc 3d0c2438 10:17 |
| ht_uk_slugs.py | EXACT | heredoc d6f7bf77 12:08 |
| verify_w1.py | EXACT | Write 240eafd3 21:35 + 2 sed -i |
| verify_w1_sum.py | EXACT | Write 240eafd3 21:35 |
| fetchsrc.py, ddg.py, dump_art.php, empty.tsv | EXACT | lived in the session scratchpad ROOT (not w2); placed in w2. fetchsrc.py: heredoc 05:53 + sed -i (IMP env); ddg.py: second heredoc (first attempt errored); empty.tsv is an empty file (`: > empty.tsv`) |
| tr_aistudio.py | DELETED before reboot | Write 3d0c2438 11:08, `rm ../tr_aistudio.py` at 11:13 on 12-17. Not part of last state; original content kept in _deleted/tr_aistudio.py |
| vw1/result.tsv | MISSING | Output of verify_w1.py/verify_w1_sum.py (30 model batches, wave-1 verdicts); only the script is in transcripts, the real data was never printed in full. A sandbox rerun produces a placeholder with all verdicts "none", so it was NOT written. |

## Template copies (git-ignored data dirs, original relative paths kept)

| File | Status | Note |
|---|---|---|
| a46/uk_pipe.sh | EXACT | derived chain a9 (heredoc 65d945ae) -> sed chain a232..a202..a274..a157..a46 (all `sed s/uk_in_X/uk_in_Y/`, header keeps "article 202"); verified byte-equal to the a90 copy printed at 3efde75f 01:51 apart from the uk_in id |
| a46/build_tr.py | EXACT | one-line stub `print("build_tr skipped: UK draft from gen_uk.py")` (a202 printf 1c6faa50 00:40, copied down the chain) |
| a46/gen_ru.py gen_uk.py sql1.php pd.php pd2.php facts.q phrases_*.txt out/uk_check_prompt_head.txt | EXACT | heredocs/edits replayed (prompt head chain re-run with `&&` relaxed because article data files are absent) |
| a279/mk_deploy.py sql1.php rev2.php pdesc.php pd.php rev.php gen_*.py edits_*.py uk_pipe.sh ... | EXACT | |
| a318/pd.php, sql1/sql2.php, mk_deploy.py, gen_*.py, ... | EXACT | |
| a235/set_desc_one.php (+ build_tr.py full version, gen_ru.py, helper php) | EXACT | Write cb2a98a6 16:44 |
| a165/gen_ru.py gen_uk.py edits_ru.py edits_uk.py out/uk_check_prompt_head.txt mk_deploy.py ... | EXACT | |
| a169/* (gen_ru/gen_uk/edits_uk/mk_deploy/pd.php/sql1.php/uk_pipe.sh/build_tr.py/phrases/facts.q/out head) | EXACT | |
| a337/gen_ru.py gen_uk.py facts.q mk_deploy.py phrases_ru.txt phrases_uk.txt pd.php sql1.php uk_pipe.sh build_tr.py | EXACT | no out/uk_check_prompt_head.txt (a337 never had one) |

Only code/config files of these dirs were restored (.py .php .sh phrases_*.txt facts.q and the prompt head); article data (ls/, prod/, src/, deploy_*.json, new_*.html, logs) is not recoverable and is git-ignored anyway.

## Residual risks
- Prompt-head chain and phrases files of a46..a337 were rebuilt with `&&` relaxed to `;` (data files were missing in the sandbox); original commands succeeded, so effect is identical.
- Transcript files contain each tool call twice (executed form with decoded unicode, raw API-blob form without result); only the executed form was replayed.
- Replay cannot see changes made outside tool calls (manual edits by the owner).

## Checks
python ast.parse on 49 .py, `bash -n` on 10 .sh, `lsphp74 -l` on 23 .php: all pass.
.gitignore: `a[0-9]*/ vw1/ *.log __pycache__/`.

## Main-session verification (2026-12-18)
- a118/dump.php was missing (prep_article.py depends on it). Restored from the heredoc in session 240eafd3 (2026-12-17 20:00); no later writes to it. Matches the `head -15` output of session d3f3f8e0 except one blank line the output did not show. Status: EXACT (whitespace).
- KB.md: header lines 3 14 19 32 41 49 58 69 88 equal the pre-reboot grep; no duplicate lines; a169 and a337 lines present.
- End-to-end on article 337 (read-only): prep_article.py OK; write_site.sh dry-run -> every field "same" vs DB; check_article.py with the pre-write text from save/blog_337_before_20261218_122156.json -> the same 4 "ok" lines as before the reboot.
- vw1/result.tsv stays MISSING (wave-1 model findings per article). The queue order is in the handoff prompt; per-article findings must be re-read from save/reports/blog_audit_wave1_20261217.xlsx or regenerated with verify_w1.py.
