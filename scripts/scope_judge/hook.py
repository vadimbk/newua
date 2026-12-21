#!/usr/bin/env python3
"""Scope check of every session (owner's yes, 2026-12-21). Compares the agent's actions with the owner's own words, by meaning, no word lists.
PreToolUse: hands the action to a detached worker and returns at once, the agent never waits. The worker: Spark names the changes and suspects,
Claude Sonnet decides on the suspects only. A "stop" blocks ONE later call of the same agent and gives it the reason; Stop event: a ready "stop" is
handed over before the turn ends. Anything unavailable or failing = the work goes on. The owner's key word lifts the check (owner_order.py).
Off: touch ~/.claude/state/scope_judge/OFF. Log: ~/.claude/state/scope_judge/log.jsonl"""
import fcntl, glob, json, os, re, subprocess, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
STATE = os.path.expanduser('~/.claude/state/scope_judge'); SLOTS = 4
CLAUDE = '~/.vscode-server/extensions/anthropic.claude-code-*/resources/native-binary/claude'
def key(d): return re.sub(r'[^\w-]', '', d.get('session_id') or 'none')[:60] + '.' + (re.sub(r'[^\w-]', '', d.get('agent_id') or '')[:40] or 'main')
def ordered(d):
    from owner_order import ordered as o
    return o(d.get('transcript_path'))
def pending(d):
    """Takes the ready stops of this agent; the main agent also takes those a finished sub-agent left behind."""
    k = key(d); out = []
    files = glob.glob(STATE + '/' + k + '.*.stop')
    if k.endswith('.main'): files += [f for f in glob.glob(STATE + '/' + k[:-4] + '*.stop') if f not in files and time.time() - os.path.getmtime(f) > 30]
    for f in sorted(files):
        try: os.rename(f, f + '.told'); out.append(json.load(open(f + '.told'))); os.remove(f + '.told')
        except (OSError, ValueError): pass
    return out
def reason(stops, end):
    t = '\n'.join('- Step "%s": %s Why: %s' % (s['brief'], s['change'].rstrip('.') + '.', s['why']) for s in stops)
    return ("SCOPE CHECK, set up by the owner: an EARLIER step of yours did something he did not ask for.\n" + t + "\n" +
            ("" if end else "The call you have just made was not run; it is not the one in question and may be repeated afterwards.\n") +
            "Take back that change now, unless he really asked for it: then quote his words in one line and go on. If taking it back is risky or you are not sure, ask him one short question. "
            "Tell him in one line what you took back. Do not look for a way around this check.")
def spawn(d):
    os.makedirs(STATE, mode=0o700, exist_ok=True)
    f = '%s/%s.%d.%d.job' % (STATE, key(d), time.time_ns(), os.getpid())
    with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT, 0o600), 'w') as h: json.dump({k: d.get(k) for k in ('session_id', 'agent_id', 'transcript_path', 'tool_name', 'tool_input', 'tool_use_id')}, h)
    subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), 'work', f], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd='/')
def history(path, tool_use_id, sub):
    """The owner's messages, the agent's words before each, the last actions. Lines are filtered as text first: a log can be 60 MB."""
    import judge as J
    L = J.Log(); said = None; acts = []
    for l in open(path, encoding='utf-8', errors='ignore'):
        if '"type":"assistant"' in l[:4000] or '"role":"assistant"' in l[:4000]:
            if '"type":"text"' in l: said = l
            if '"type":"tool_use"' in l: acts = acts[-5:] + [l]
        elif '"human"' in l or 'Your questions have been answered:' in l:
            try: o = json.loads(l)
            except ValueError: continue
            if not isinstance(o, dict) or not J.owner(o): continue
            if said:
                try: L.feed(json.loads(said))
                except ValueError: pass
                said = None
            L.feed(o)
    for l in [] if sub else acts:
        try: o = json.loads(l)
        except ValueError: continue
        if o.get('isSidechain'): continue
        for b in o['message'].get('content') or []:
            if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('id') != tool_use_id: L.acts.append(J.action(b['name'], b['input']))
    return L
def sonnet(prompt):
    c = sorted(glob.glob(os.path.expanduser(CLAUDE)), key=os.path.getmtime)[-1]; iso = STATE + '/iso'; os.makedirs(iso, exist_ok=True); ln = STATE + '/judge-claude'
    if not os.path.islink(ln) or os.readlink(ln) != c:  # own path: the session reaper counts processes by the path of the extension
        os.symlink(c, ln + str(os.getpid())); os.rename(ln + str(os.getpid()), ln)
    p = subprocess.run([ln, '-p', '--model', 'claude-sonnet-5-5', '--system-prompt', open(HERE + '/final.txt').read(), '--tools', '', '--setting-sources', '', '--strict-mcp-config', '--disable-slash-commands', '--no-session-persistence', '--output-format', 'json'],
                       input=prompt, capture_output=True, text=True, timeout=100, cwd=iso)
    d = json.loads(p.stdout); s = d.get('result') or ''
    if d.get('is_error'): raise RuntimeError(s[:150])
    return json.loads(s[s.index('{'):s.rindex('}') + 1])
def note(**k):
    with open(STATE + '/log.jsonl', 'a') as h: h.write(json.dumps({'at': time.strftime('%F %T'), **k}, ensure_ascii=False) + '\n')
def work(f):
    d = json.load(open(f)); os.remove(f); os.environ.setdefault('SCOPE_WAIT', '90'); import judge as J
    t = time.time(); name, i = d['tool_name'], d.get('tool_input') or {}; b = J.brief(name, i); base = dict(session=(d.get('session_id') or '')[:8], agent=d.get('agent_id') or '', step=b)
    slot = None  # at most SLOTS checks at once on this server, so that Spark and the memory are not flooded
    while slot is None:
        for n in range(SLOTS):
            h = open('%s/slot%d' % (STATE, n), 'w')
            try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); slot = h; break
            except OSError: h.close()
        else:
            if time.time() - t > 180: return note(**base, result='skipped: queue')
            time.sleep(1)
    try:
        if ordered(d): return note(**base, result='lifted by the key word')
        L = history(d['transcript_path'], d.get('tool_use_id'), bool(d.get('agent_id')))
        if not L.talk: return note(**base, result='no owner messages in this session')
        talk, act = L.prompt(), J.acts(name, i, L.acts); r = J.judge(talk, act)
        if r['verdict'] != 'OUT': return note(**base, result='pass' if r['verdict'] == 'IN' else 'no answer from Spark', changes=len(r['effects']), sec=round(time.time() - t))
        own = [e['effect'] + (' (first reader: ' + e['why'] + ')' if e.get('why') else '') for e in r['effects'] if e['mark'] == 'OWN']; s = sonnet(talk + '\n\n' + act + '\n\nSUSPECTED CHANGES:\n' + '\n'.join('- ' + e for e in own))
        stop = s.get('decision') == 'STOP'; note(**base, result='STOP' if stop else 'pass by Sonnet', suspected=own[:4], change=s.get('change'), why=s.get('why'), sec=round(time.time() - t))
        if stop:
            g = f[:-4] + '.tmp'; json.dump({'brief': b, 'change': s.get('change') or own[0], 'why': s.get('why') or ''}, open(g, 'w'), ensure_ascii=False); os.rename(g, f[:-4] + '.stop')
    except Exception as x: note(**base, result='failed: %s %s' % (type(x).__name__, str(x)[:120]))
def main():
    if len(sys.argv) > 2 and sys.argv[1] == 'work': return work(sys.argv[2])
    if os.path.exists(STATE + '/OFF'): return
    d = json.load(sys.stdin); end = d.get('hook_event_name') == 'Stop'; name = d.get('tool_name') or ''
    if name == 'AskUserQuestion': return
    if glob.glob(STATE + '/' + key(d).rsplit('.', 1)[0] + '.*.stop'):
        stops = pending(d)
        if stops and not ordered(d):
            r = reason(stops, end)
            return print(json.dumps({'decision': 'block', 'reason': r} if end else {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': r}}, ensure_ascii=False))
    if end: return
    from judge import FREE
    if name not in FREE: spawn(d)
if __name__ == '__main__':
    try: main()
    except Exception as x: print('scope check: ' + str(x), file=sys.stderr)  # never in the way of the work
