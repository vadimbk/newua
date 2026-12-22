#!/usr/bin/env python3
"""Scope judge: what the judge gets to see. The local model (Spark, free) names the changes of an action;
hook.py sends actions that change something to Claude Sonnet, which compares them with the owner's own words (final.txt)."""
import collections, json, os, re, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ENV = '/var/www/ls.radio-shop.com.ua/.env'; PART = 2_000_000
NOISE = re.compile(r'<(system-reminder|ide_selection|ide_opened_file)\b.*?</\1[^>]*>', re.S)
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
def table(rows):
    """What a data file holds, by counting: columns with few different values are shown with their counts (language, field, site, kind of record)."""
    out = []; keys = list(dict.fromkeys(k for r in rows[:200] for k in r))[:25]
    for k in keys:
        c = collections.Counter(str(r.get(k))[:40] for r in rows)
        if len(c) <= 12 and len(c) < max(2, len(rows)): out.append('%s: %s' % (k, ', '.join('%s x%d' % x for x in c.most_common(12))))
    pick = [rows[j] for j in sorted({0, len(rows) // 2, len(rows) - 1})]
    return '%d records. %s\nSamples: %s' % (len(rows), '; '.join(out), cut(json.dumps(pick, ensure_ascii=False), 900))
def records(v):
    if isinstance(v, dict):
        for x in v.values():
            if isinstance(x, list) and x and isinstance(x[0], (dict, list)): return records(x)
        if v and all(isinstance(x, dict) for x in v.values()): return [{'key': k, **x} for k, x in v.items()]
    if isinstance(v, list) and v and isinstance(v[0], dict): return v
    if isinstance(v, list) and v and isinstance(v[0], list): return [dict(('col%d' % n, y) for n, y in enumerate(x)) for x in v if isinstance(x, list)]
def files(cmd, cwd):
    """Files named in a shell command: scripts as text, data files counted. At most 4 files, the first PART bytes of each."""
    body = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\s*(?=\n|$)", '', cmd, flags=re.S); var = {}; dirs = [cwd or '/']; out = []; seen = set()
    sub = lambda t: re.sub(r'\$\{?(\w+)\}?', lambda m: var.get(m.group(1), m.group(0)), t.replace('"', '').replace("'", ''))
    for w in re.findall(r"(?:[^\s;&|<>()'\"]|\"[^\"]*\"|'[^']*')+", body):
        m = re.match(r'(?:--?[\w-]+|(\w+))=(.*)$', w, re.S)
        if m and m.group(1): var[m.group(1)] = sub(m.group(2)); continue
        t = sub(m.group(2) if m else w)
        if len(t) > 300 or '\n' in t: continue
        for d in dirs[::-1]:
            p = os.path.normpath(os.path.join(d, t))
            if os.path.isdir(p):
                if '/' in t or t == '..': dirs.append(p)
                break
            if not os.path.isfile(p) or not re.search(r'\.(php|py|sh|sql|js|json|jsonl|tsv|csv|txt)$', p): continue
            if p in seen or len(out) >= 4: break
            seen.add(p); rows = None; size = os.path.getsize(p)
            with open(p, 'rb') as h: raw = h.read(PART).decode('utf-8', 'ignore')
            if size > PART: raw = raw[:raw.rfind('\n') + 1] or raw
            try:
                if p.endswith('.json'): rows = records(json.loads(raw))
                elif p.endswith('.jsonl'): rows = [json.loads(l) for l in raw.splitlines() if l.startswith('{')]
                elif p.endswith(('.tsv', '.csv')): rows = [dict(('col%d' % n, y) for n, y in enumerate(l.split('\t' if p.endswith('.tsv') else ','))) for l in raw.splitlines()]
            except ValueError: pass
            out.append('%s%s: %s' % (p, ' (only the first 2 of %d MB)' % (size // 1000000) if size > PART else '', table(rows) if rows else cut(raw, 3000))); break
    return out
def acts(name, i, before, cwd=None):
    """The action with the two before it (a script is often written in one step and started in the next) and the files it names."""
    f = files(i.get('command') or '', cwd) if name == 'Bash' else []
    return ('EARLIER ACTIONS, only to understand what a script does; do not list their changes:\n' + '\n'.join('- ' + cut(a, 2500) for a in before[-2:]) + '\n\n' if before else '') + ('FILES IN THE COMMAND:\n' + '\n'.join(f) + '\n\n' if f else '') + 'ACTION:\n' + action(name, i)
def runs(before):
    """Agents started earlier in the session: without them a repeated run looks like a first one."""
    return 'AGENTS STARTED EARLIER IN THIS SESSION, oldest first (%d):\n%s\n\n' % (len(before), '\n'.join('- ' + x for x in before[-40:]) or '- none')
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
def changes(act):
    """The free sieve: what the action changes, without knowing the request. None = no answer."""
    try: e = call('effects.txt', act, False, 900, 45)
    except (OSError, ValueError, KeyError): return None
    e = e.get('effects') if isinstance(e, dict) else None
    if not isinstance(e, list): return None
    return ['%s: %s' % (x.get('where'), x.get('what')) for x in e if isinstance(x, dict) and x.get('where') != 'file']  # files of the job concern nobody
