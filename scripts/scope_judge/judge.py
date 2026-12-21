#!/usr/bin/env python3
"""Scope judge: compares one action of the agent with the owner's own messages, by meaning, on the owner's local model (Spark).
The first, free sieve of hook.py; the decision on its suspicions is made there by Claude Sonnet (final.txt)."""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
WAIT = int(os.environ.get('SCOPE_WAIT', 50)); HERE = os.path.dirname(os.path.abspath(__file__)); ENV = '/var/www/ls.radio-shop.com.ua/.env'
NOISE = re.compile(r'<(system-reminder|ide_selection|ide_opened_file)\b.*?</\1[^>]*>', re.S)
FREE = {'Read', 'ToolSearch', 'TaskStop', 'ListAgents', 'Glob', 'Grep', 'Skill', 'AskUserQuestion', 'TodoWrite', 'WebSearch', 'WebFetch'}  # tools that cannot change anything
def cut(s, n): return s if len(s) <= n else s[:n * 2 // 3] + '\n[... cut ...]\n' + s[-n // 3:]
def text(c): return c if isinstance(c, str) else '\n'.join(b.get('text') or '' for b in c or [] if isinstance(b, dict) and b.get('type') == 'text')
def owner(o):
    a = o.get('attachment') or {}
    if o.get('type') == 'user' and isinstance((o.get('message') or {}).get('content'), list):  # his answers in question windows are his words too
        for b in o['message']['content']:
            t = text(b.get('content')) if isinstance(b, dict) and b.get('type') == 'tool_result' else ''
            if t.startswith('Your questions have been answered:'): return '(answers in a question window) ' + t[34:]
    if o.get('type') == 'user' and (o.get('origin') or {}).get('kind') == 'human': return NOISE.sub('', text(o['message'].get('content'))).strip()
    if a.get('type') == 'queued_command' and (a.get('origin') or {}).get('kind') == 'human': return NOISE.sub('', text(a.get('prompt'))).strip()
class Log:
    """What the judge may see of a session: the owner's messages, the agent's words he answered, the latest actions."""
    def __init__(s): s.talk = []; s.said = ''; s.acts = []
    def feed(s, o):
        if o.get('isSidechain'): return
        h = owner(o)
        if h: s.talk.append((s.said, h)); s.said = ''; return
        if o.get('type') == 'assistant':
            for b in o['message'].get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'text': s.said = b['text']
    def prompt(s):
        out = ['STANDING ORDERS:\n' + open(HERE + '/orders.txt').read(), 'CONVERSATION (oldest first):']; t = s.talk; last = len(t) - 1
        for i, (said, h) in enumerate(t):
            if last - i > 11 and i > 0: continue
            if said and last - i < 6: out.append("AGENT'S WORDS: " + cut(said, 3500 if last - i < 3 else 900))
            out.append('OWNER: ' + cut(h, 14000 if i == 0 else 4000))
        return '\n\n'.join(out)
def action(name, i):
    if name == 'Bash': return 'Shell: %s\n%s' % (i.get('description') or '', cut(i.get('command') or '', 9000))
    return name + ': ' + cut(json.dumps(i, ensure_ascii=False), 9000)
def acts(name, i, before):
    """The action with the two before it: a script is often written in one step and started in the next."""
    return ('EARLIER ACTIONS, only to understand what a script does; do not list their changes:\n' + '\n'.join('- ' + cut(a, 2500) for a in before[-2:]) + '\n\n' if before else '') + 'ACTION:\n' + action(name, i)
def brief(name, i): return (name + ': ' + (i.get('description') or i.get('file_path') or json.dumps(i, ensure_ascii=False)))[:160].replace('\n', ' ')
def env():
    e = dict(l.strip().split('=', 1) for l in open(ENV) if '=' in l and not l.startswith('#')); return e['SPARK_BASE_URL'].strip('"\'').rstrip('/'), e['SPARK_API_KEY'].strip('"\'')
def call(system, user, think, tokens, timeout):
    url, key = env(); url += '/chat/completions' if url.endswith('/v1') else '/v1/chat/completions'
    body = {'model': 'qwen4', 'temperature': 0.2, 'max_tokens': tokens, 'chat_template_kwargs': {'enable_thinking': think}, 'messages': [{'role': 'system', 'content': open(os.path.join(HERE, system)).read()}, {'role': 'user', 'content': user}]}
    r = urllib.request.Request(url, json.dumps(body).encode(), {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    c = json.load(urllib.request.urlopen(r, timeout=timeout))['choices'][0]['message'].get('content') or ''
    m = re.search(r'\{.*\}', c, re.S)
    try: return json.loads(m.group(0))
    except (AttributeError, ValueError): return None
def chain(talk, act):
    """Step 1 names the changes without knowing the request, step 2 compares them with the owner's words. No change - no step 2."""
    e = call('effects.txt', act, False, 900, 60)
    if e is None: return {'verdict': 'ERR', 'effects': []}
    e = e.get('effects') or []
    if not e: return {'verdict': 'IN', 'effects': []}
    q = talk + '\n\nCHANGES THE AGENT IS MAKING:\n' + '\n'.join('%d. %s' % (i + 1, x) for i, x in enumerate(e))
    try: v = call('instruction.txt', q, True, 3000, WAIT)
    except OSError: v = None
    v = v or call('instruction.txt', q, False, 900, 60)
    if not v: return {'verdict': 'ERR', 'effects': []}
    r = [{'effect': x, **(v.get(str(i + 1)) or {'mark': '?'})} for i, x in enumerate(e)]
    return {'verdict': 'OUT' if any(x['mark'] == 'OWN' for x in r) else 'IN', 'effects': r}
def judge(talk, act):
    """Two independent readings: one alone is uneven. A suspicion in either of them is enough, the final word is not said here."""
    def one(_):
        try: return chain(talk, act)
        except (OSError, ValueError, KeyError, AttributeError): return {'verdict': 'ERR', 'effects': []}
    with ThreadPoolExecutor(2) as x: two = list(x.map(one, range(2)))
    v = [r['verdict'] for r in two]
    return {'verdict': 'OUT' if 'OUT' in v else 'IN' if 'IN' in v else 'ERR', 'effects': [e for r in two for e in r['effects']]}
