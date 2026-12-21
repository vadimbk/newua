#!/usr/bin/env python3
"""slow_fetch.py <list.tsv> <out dir> <pause s>: polite one by one download (web archive), channels in turn, a refused channel rests for a minute."""
import os, re, subprocess, sys, time
lst, out, pause = sys.argv[1], sys.argv[2], float(sys.argv[3]); os.makedirs(out, exist_ok=True)
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
ch = [''] + [m.group(2).strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', env, re.M)]; rest = [0] * len(ch); n = 0; ok = 0; todo = [l.rstrip('\n').split('\t') for l in open(lst)]; tries = {}
while todo:
    f, u = todo.pop(0); p = os.path.join(out, f)
    if os.path.exists(p): continue
    c = min(range(len(ch)), key=lambda i: (rest[i] > time.time(), rest[i], (i - n) % len(ch))); n += 1
    if rest[c] > time.time(): time.sleep(rest[c] - time.time())
    e = dict(os.environ)
    if ch[c]: e['https_proxy'] = e['http_proxy'] = ch[c]
    r = subprocess.run(['curl', '-sL', '--compressed', '--connect-timeout', '15', '-m', '60', '-o', p + '.part', '-w', '%{http_code}', u], capture_output=True, text=True, env=e)
    if r.returncode == 0 and r.stdout == '200': os.replace(p + '.part', p); ok += 1; rest[c] = time.time() + pause
    else:
        rest[c] = time.time() + 60; tries[f] = tries.get(f, 0) + 1
        if r.stdout not in ('404', '410') and tries[f] < 5: todo.append([f, u])
print('ok', ok, 'failed', [k for k, v in tries.items() if not os.path.exists(os.path.join(out, k))])
