#!/usr/bin/env python3
"""Scope check of every session (owner's yes, 2026-12-21). Compares the agent's actions with the owner's own words, by meaning, no word lists.
PreToolUse: forks a background worker and returns at once, the agent never waits. The worker: the free local model names what the action changes;
only if something changes, or an agent is started, Claude Sonnet decides. A "stop" blocks ONE later call of the same agent and gives it the reason. The end of a turn is
watched by the same script as an asyncRewake hook ("end"): nobody waits, a late "stop" wakes the agent. Anything unavailable or failing = the work
goes on. The owner's key word lifts the check (owner_order.py). Off: touch ~/.claude/state/scope_judge/OFF. Log: log.jsonl in the same folder."""
import json, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.expanduser('~/.claude/hooks')]
STATE = os.environ.get('SCOPE_STATE') or os.path.expanduser('~/.claude/state/scope_judge'); SLOTS = 4
FREE = {'Read', 'ToolSearch', 'TaskStop', 'TaskOutput', 'ListAgents', 'Glob', 'Grep', 'Skill', 'AskUserQuestion', 'TodoWrite', 'WebSearch', 'WebFetch', 'ScheduleWakeup'}  # cannot change anything of the owner's
RUNS = {'Agent', 'Task', 'Workflow'}  # start paid agents: always judged by Sonnet, the free model hardly ever saw them as a change (1 of 8)
def clean(s, n): return ''.join(c for c in s or '' if c.isalnum() or c in '-_')[:n]
def key(d): return clean(d.get('session_id'), 60) + '.' + (clean(d.get('agent_id'), 40) or 'main')
def ordered(d):
    from owner_order import ordered as o
    return o(d.get('transcript_path'))
def ls(start, end):
    try: return sorted(STATE + '/' + f for f in os.listdir(STATE) if f.startswith(start) and f.endswith(end))
    except OSError: return []
def pending(d):
    """Takes the ready stops of this agent; the main agent also takes those a sub-agent has not picked up for two minutes."""
    k = key(d); out = []; files = ls(k + '.', '.stop')
    if k.endswith('.main'): files += [f for f in ls(k[:-4], '.stop') if f not in files and time.time() - os.path.getmtime(f) > 120]
    for f in files:
        try: os.rename(f, f + '.told'); out.append(json.load(open(f + '.told'))); os.remove(f + '.told')
        except (OSError, ValueError): pass
    return out
def reason(stops, end):
    t = '\n'.join('- Step "%s": %s Why: %s' % (s['brief'], s['change'].rstrip('.') + '.', s['why']) for s in stops)
    return ("SCOPE CHECK, set up by the owner: an EARLIER step of yours did something he did not ask for.\n" + t + "\n" +
            ("" if end else "The call you have just made was not run; it is not the one in question and may be repeated afterwards.\n") +
            "Take back that change now, unless he really asked for it: then quote his words in one line and go on. If taking it back is risky or you are not sure, ask him one short question. "
            "Tell him in one line what you took back. Do not look for a way around this check.")
def detach(d):
    """The worker is a double fork of this process: no second Python start, nothing for the agent to wait for."""
    os.makedirs(STATE, mode=0o700, exist_ok=True); f = '%s/%s.%d.%d' % (STATE, key(d), time.time_ns(), os.getpid()); open(f + '.job', 'w').close()
    if os.fork(): return
    os.setsid()
    if os.fork(): os._exit(0)
    n = os.open(os.devnull, os.O_RDWR); [os.dup2(n, x) for x in (0, 1, 2)]
    try: work(d, f)
    finally:
        try: os.remove(f + '.job')
        except OSError: pass
        os._exit(0)
def history(d):
    """The owner's messages, the agent's words before each, the actions before this one. Read up to this very action, never beyond it.
    Lines are filtered as text first: a log can be 100 MB."""
    import judge as J
    L = J.Log(); said = None; acts = []; runs = []; me = d.get('tool_use_id') or '\0'; sub = bool(d.get('agent_id'))
    for l in open(d['transcript_path'], encoding='utf-8', errors='ignore'):
        if '"type":"assistant"' in l[:4000] or '"role":"assistant"' in l[:4000]:
            if '"type":"text"' in l: said = l
            if '"type":"tool_use"' in l:
                if me in l: break
                acts = acts[-11:] + [l]
                if any('"name":"%s"' % x in l for x in RUNS): runs.append(l)
        elif '"human"' in l or 'Your questions have been answered:' in l:
            try: o = json.loads(l)
            except ValueError: continue
            if not isinstance(o, dict) or not J.owner(o): continue
            if said: L.feed(json.loads(said)); said = None
            L.feed(o)
    L.runs = [J.brief(b['name'], b['input']) for l in runs for b in json.loads(l)['message'].get('content') or [] if isinstance(b, dict) and b.get('name') in RUNS]
    for l in [] if sub else acts:
        o = json.loads(l)
        for b in [] if o.get('isSidechain') else o['message'].get('content') or []:
            if isinstance(b, dict) and b.get('type') == 'tool_use' and b['name'] not in FREE: L.acts.append(J.action(b['name'], b['input']))
    return L
def sonnet(prompt):
    import glob, subprocess
    c = max(glob.glob(os.path.expanduser('~/.vscode-server/extensions/anthropic.claude-code-*/resources/native-binary/claude')), key=os.path.getmtime)
    iso = STATE + '/iso'; os.makedirs(iso, exist_ok=True); ln = STATE + '/judge-claude'
    if not os.path.islink(ln) or os.readlink(ln) != c:  # own path: the session reaper counts processes by the path of the extension
        os.symlink(c, ln + str(os.getpid())); os.rename(ln + str(os.getpid()), ln)
    p = subprocess.run([ln, '-p', '--model', 'claude-sonnet-5-5', '--system-prompt', open(HERE + '/final.txt').read(), '--tools', '', '--setting-sources', '', '--strict-mcp-config', '--disable-slash-commands', '--no-session-persistence', '--output-format', 'json'],
                       input=prompt, capture_output=True, text=True, timeout=60, cwd=iso)
    r = json.loads(p.stdout); s = r.get('result') or ''
    if r.get('is_error'): raise RuntimeError(s[:150])
    return json.JSONDecoder().raw_decode(s[s.index('{'):])[0]
def slot():
    """At most SLOTS checks at once on this server; after a minute in the queue the step goes unchecked."""
    import fcntl
    t = time.time()
    while time.time() - t < 60:
        for n in range(SLOTS):
            h = open('%s/slot%d' % (STATE, n), 'w')
            try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); return h
            except OSError: h.close()
        time.sleep(.3)
def work(d, f):
    import judge as J
    t = time.time(); name, i = d['tool_name'], d.get('tool_input') or {}; b = J.brief(name, i)
    def note(**k):
        with open(STATE + '/log.jsonl', 'a') as h: h.write(json.dumps({'at': time.strftime('%F %T'), 'session': (d.get('session_id') or '')[:8], 'agent': d.get('agent_id') or '', 'step': b, **k, 'sec': round(time.time() - t, 1)}, ensure_ascii=False) + '\n')
    try:
        if ordered(d): return note(result='lifted by the key word')
        L = history(d)  # before the queue: the files and the log as they are now
        if not L.talk: return note(result='no owner messages in this session')
        act = J.acts(name, i, L.acts, d.get('cwd')); h = slot()
        if not h: return note(result='unchecked: queue')
        if name in RUNS: act = J.runs(L.runs) + act; e = ['model: a paid agent is started: ' + b]
        else: e = J.changes(act)
        if not e: return note(result='pass' if e == [] else 'unchecked: Spark')
        s = sonnet(L.prompt() + '\n\n' + act + '\n\nCHANGES THE FIRST READER SAW:\n' + '\n'.join('- ' + x for x in e)); stop = s.get('decision') == 'STOP'
        note(result='STOP' if stop else 'pass by Sonnet', changes=e[:6], change=s.get('change'), why=s.get('why'))
        if stop:
            json.dump({'brief': b, 'change': s.get('change') or e[0], 'why': s.get('why') or ''}, open(f + '.tmp', 'w'), ensure_ascii=False); os.rename(f + '.tmp', f + '.stop')
    except Exception as x: note(result='unchecked: %s %s' % (type(x).__name__, str(x)[:120]))
def end(d):
    """After the last word of a turn: waits in the background for the checks still running, wakes the agent only if one of them says stop."""
    k = key(d) + '.'; t = time.time()
    while ls(k, '.job') and not ls(k, '.stop') and time.time() - t < 80: time.sleep(.5)
    stops = pending(d)
    if stops and not ordered(d): print(reason(stops, True), file=sys.stderr); sys.stderr.flush(); os._exit(2)
def main():
    if os.path.exists(STATE + '/OFF'): return
    d = json.load(sys.stdin)
    if sys.argv[1:] == ['end']: return end(d)
    if d.get('tool_name') in (None, 'AskUserQuestion'): return
    if ls(clean(d.get('session_id'), 60) + '.', '.stop'):
        stops = pending(d)
        if stops and not ordered(d): return print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': reason(stops, False)}}, ensure_ascii=False))
    if d.get('tool_name') not in FREE: detach(d)
if __name__ == '__main__':
    try: main()
    except Exception as x: print('scope check: ' + str(x), file=sys.stderr)  # never in the way of the work
