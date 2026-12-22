#!/usr/bin/env python3
"""lang_complete.py --config=<config.php> --dir=<work dir> [--dry-run]: HOEGERT cards with one language row get the other one at once.
1. ru_row_add.php auto: from a size sibling whose name differs only by the size;
2. the cards left (no sibling): their names are translated in ONE AI Studio request (tools/aistudio_translate.py), the answer is checked
   (the same cards, the article in brackets kept, no letters of the other language) and ru_row_add.php auto --translations writes the rows.
Exit 0 when no card is left with one language, 2 when the translation was not received or failed a check (the caller stops then).
hoegert_db.php plan runs this script by itself. Journals and the prompt/answer files go to --dir."""
import os, re, subprocess, sys, time
OPT = {a[2:].split('=')[0]: (a.split('=', 1)[1] if '=' in a else '1') for a in sys.argv[1:] if a[:2] == '--'}
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
PHP = '/usr/local/lsws/lsphp74/bin/php'; CFG = OPT['config']; DIR = OPT['dir']; DRY = ['--dry-run'] if 'dry-run' in OPT else []
os.makedirs(DIR, exist_ok=True); TS = time.strftime('%Y%m%d_%H%M%S')
ART = lambda s: (re.search(r'\(([^()]+)\)\s*$', s.strip()) or [None, ''])[1].strip()


def auto(extra, tag):
    r = subprocess.run([PHP, HERE + '/ru_row_add.php', 'auto', '--config=' + CFG, '--journal=%s/lang_%s_%s.json' % (DIR, tag, TS)] + extra + DRY,
                       capture_output=True, text=True)
    sys.stdout.write(r.stdout + r.stderr)
    if r.returncode: sys.exit('ru_row_add.php failed')
    return [l.split('\t')[1:4] for l in r.stdout.splitlines() if l.startswith('DEFECT\t')]


left = auto([], 'sibling')
if not left: sys.exit(0)
src = {'2': 'Ukrainian', '3': 'Russian'}; dst = {'2': 'Russian', '3': 'Ukrainian'}
prompt = ('TASK: product names of a Ukrainian tool shop (brand HOEGERT). Each line: card id, target language id, the name in the other language.\n'
          'Target 2 = Russian (from Ukrainian), target 3 = Ukrainian (from Russian). Translate the name only, the way a shop names the product.\n'
          'Keep exactly: the brand HOEGERT, the article in the last brackets, every number, size, unit and the inch sign ("), straight quotes.\n'
          'No added or dropped words, no explanations. Answer with ONE code block, one line per input line, in the input order:\n'
          '<card id><TAB><target language id><TAB><translated name>\n\nINPUT:\n' + ''.join('%s\t%s\t%s\n' % (p, l, n) for p, l, n in left))
pf = '%s/lang_prompt_%s.txt' % (DIR, TS); open(pf, 'w', encoding='utf-8').write(prompt)
print('AI Studio:', len(left), 'names', flush=True)
subprocess.run([sys.executable, ROOT + '/tools/aistudio_translate.py', pf])
try: ans = open(pf + '.out.txt', encoding='utf-8').read()
except OSError: sys.stderr.write('no AI Studio answer: %s.out.txt\n' % pf); sys.exit(2)
ans = re.sub(r'^```\w*\n|```\s*$', '', ans.strip(), flags=re.M)
got = {}
for l in ans.splitlines():
    x = l.split('\t')
    if len(x) == 3 and x[0].strip().isdigit(): got[(x[0].strip(), x[1].strip())] = x[2].strip().replace('\u201c', '"').replace('\u201d', '"')
bad = []
for p, l, n in left:
    t = got.get((p, l))
    if not t: bad.append('%s/%s: no translation' % (p, l)); continue
    if ART(t) != ART(n): bad.append('%s/%s: article changed: %s' % (p, l, t))
    if re.search(r'[іїєґІЇЄҐ]' if l == '2' else r'[ыэъёЫЭЪЁ]', t): bad.append('%s/%s: letters of the other language: %s' % (p, l, t))
    print('%s/%s  %s  ->  %s' % (p, l, n, t))
if bad or len(got) != len(left): sys.stderr.write('translation failed the checks:\n' + '\n'.join(bad) + '\n'); sys.exit(2)
tf = '%s/lang_translations_%s.tsv' % (DIR, TS)
open(tf, 'w', encoding='utf-8').write(''.join('%s\t%s\t%s\n' % (p, l, got[(p, l)]) for p, l, _ in left))
rest = auto(['--translations=' + tf], 'translated')
sys.exit(2 if rest else 0)
