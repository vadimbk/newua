#!/usr/bin/env python3
"""Scope check of every session (owner's yes, 2026-12-21). Compares the agent's actions with the owner's own words, by meaning, no word lists.
PreToolUse: forks a background worker and returns at once, the agent never waits. The worker: the free local model names what the action changes;
only if something changes, or an agent is started, Claude Sonnet decides. A "stop" blocks ONE later call of the same agent and gives it the reason. The end of a turn is
watched by the same script as an asyncRewake hook ("end"): nobody waits, a late "stop" wakes the agent. Anything unavailable or failing = the work
goes on. The server comes first (2026-12-22: 23 workers, each with the whole 138 MB session log in memory, took it down): no check starts when memory
or CPU is short, at most PLACES workers exist and SLOTS of them work, everything heavy is done inside a slot, a worker has limits on memory and
time and the lowest priority. A step that finds no place goes unchecked. The owner's key word lifts the check (owner_order.py). Off: touch ~/.claude/state/scope_judge/OFF. Log: log.jsonl in the same folder."""
import json, os, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.expanduser('~/.claude/hooks')]
STATE = os.environ.get('SCOPE_STATE') or os.path.expanduser('~/.claude/state/scope_judge'); SLOTS = 2; PLACES = 8; WAIT = 30; LIFE = 120
LOW_MEM = 1536 * 1024  # kB available, the same limit as in reap_claude_sessions.py
HEAP = 400 << 20; LAG = 2 << 20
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
def short():
    """Why no check may start now, or None."""
    if os.path.exists(STATE + '/OFF'): return 'off'
    with open('/proc/meminfo') as h: free = next(int(l.split()[1]) for l in h if l.startswith('MemAvailable'))
    if free < LOW_MEM: return 'memory'
    if os.getloadavg()[0] > (os.cpu_count() or 1): return 'load'
def lock(what, count):
    """One of COUNT locks or None, never waits. The kernel frees it when the last process holding it ends, however it ends."""
    import fcntl
    for n in range(count):
        h = open('%s/%s%d' % (STATE, what, n), 'w')
        try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); return h
        except OSError: h.close()
def log(d, **k):
    p = STATE + '/log.jsonl'
    try:
        if os.path.getsize(p) > 5e6: os.replace(p, p + '.1')
    except OSError: pass
    with open(p, 'a') as h: h.write(json.dumps({'at': time.strftime('%F %T'), 'session': (d.get('session_id') or '')[:8], 'agent': d.get('agent_id') or '', **k}, ensure_ascii=False) + '\n')
def limits(f):
    """Lowest CPU and disk priority, a memory limit, and a hard end: after LIFE seconds the worker dies together with its Claude."""
    import ctypes, resource, signal
    os.nice(19); ctypes.CDLL(None).syscall(251, 1, 0, 3 << 13)  # ioprio_set: idle class
    resource.setrlimit(resource.RLIMIT_AS, (HEAP, resource.getrlimit(resource.RLIMIT_AS)[1]))
    def die(*_):
        try: os.remove(f + '.job')
        except OSError: pass
        os.killpg(0, signal.SIGKILL)  # own group, see detach
    signal.signal(signal.SIGALRM, die); signal.alarm(LIFE)
def detach(d):
    """The worker is a double fork of this process: no second Python start, nothing for the agent to wait for. No place = no fork."""
    os.makedirs(STATE, mode=0o700, exist_ok=True); why = short(); place = None if why else lock('place', PLACES)
    if not place: return None if why == 'off' else log(d, step=d['tool_name'], result='unchecked: ' + (why or 'no place'), sec=0)
    f = '%s/%s.%d.%d' % (STATE, key(d), time.time_ns(), os.getpid()); open(f + '.job', 'w').close()
    if os.fork(): return
    os.setsid()
    if os.fork(): os._exit(0)
    try:
        os.setpgid(0, 0)
        n = os.open(os.devnull, os.O_RDWR); [os.dup2(n, x) for x in (0, 1, 2)]
        limits(f); work(d, f)
    finally:
        try: os.remove(f + '.job')
        except OSError: pass
        os._exit(0)
def history(d):
    """The owner's messages, the agent's words before each, the actions before this one. Read up to this very action, never beyond it.
    A log can be 100 MB and more: what was read is kept in a .hist file, only the tail is read again. The kept part ends LAG bytes before
    the end of the log, so that it never holds anything later than the action being checked."""
    import judge as J
    L = J.Log(); me = (d.get('tool_use_id') or '\0').encode(); sub = bool(d.get('agent_id')); path = d['transcript_path']
    keep = '%s/%s.hist' % (STATE, clean(os.path.basename(path), 80)); size = os.path.getsize(path); names = [b'"name":"%s"' % x.encode() for x in RUNS]
    try:
        with open(keep) as h: s = json.load(h)
        if s['pos'] > size: raise ValueError
    except (OSError, ValueError, KeyError): s = {'pos': 0, 'talk': [], 'said': None, 'acts': [], 'runs': []}; sweep()
    L.talk = [tuple(x) for x in s['talk']]; said = s['said']; acts = s['acts']; L.runs = s['runs']; pos = old = s['pos']; saved = False
    with open(path, 'rb') as h:
        h.seek(pos)
        for l in h:
            if not saved and pos + len(l) > size - LAG:
                saved = True
                if pos - old > LAG:
                    with open('%s.%d' % (keep, os.getpid()), 'w') as o: json.dump({'pos': pos, 'talk': L.talk[:1] + L.talk[1:][-40:], 'said': said, 'acts': acts, 'runs': L.runs}, o)
                    os.rename('%s.%d' % (keep, os.getpid()), keep)
            pos += len(l)
            if b'"type":"assistant"' in l[:4000] or b'"role":"assistant"' in l[:4000]:
                if b'"type":"text"' in l: said = l.decode('utf-8', 'ignore')
                if b'"type":"tool_use"' in l:
                    if me in l: break
                    acts = acts[-11:] + [l.decode('utf-8', 'ignore')]
                    if any(x in l for x in names): L.runs = L.runs + [J.brief(b['name'], b['input']) for b in json.loads(l)['message'].get('content') or [] if isinstance(b, dict) and b.get('name') in RUNS]
            elif b'"human"' in l or b'Your questions have been answered:' in l:
                try: o = json.loads(l)
                except ValueError: continue
                if not isinstance(o, dict) or not J.owner(o): continue
                if said: L.feed(json.loads(said)); said = None
                L.feed(o)
    for l in [] if sub else acts:
        o = json.loads(l)
        for b in [] if o.get('isSidechain') else o['message'].get('content') or []:
            if isinstance(b, dict) and b.get('type') == 'tool_use' and b['name'] not in FREE: L.acts.append(J.action(b['name'], b['input']))
    return L
def sweep():
    """Leftovers of old sessions and killed workers."""
    for f in ls('', '.job') + ls('', '.told') + [f for f in ls('', '') if '.hist' in f]:
        try:
            if time.time() - os.path.getmtime(f) > 2 * 86400: os.remove(f)
        except OSError: pass
def sonnet(prompt):
    import glob, resource, subprocess
    free = lambda: resource.setrlimit(resource.RLIMIT_AS, (resource.getrlimit(resource.RLIMIT_AS)[1],) * 2)  # the limit is for this script, Claude reserves more
    c = max(glob.glob(os.path.expanduser('~/.vscode-server/extensions/anthropic.claude-code-*/resources/native-binary/claude')), key=os.path.getmtime)
    iso = STATE + '/iso'; os.makedirs(iso, exist_ok=True); ln = STATE + '/judge-claude'
    if not os.path.islink(ln) or os.readlink(ln) != c:  # own path: the session reaper counts processes by the path of the extension
        os.symlink(c, ln + str(os.getpid())); os.rename(ln + str(os.getpid()), ln)
    p = subprocess.run([ln, '-p', '--model', 'claude-sonnet-5-5', '--system-prompt', open(HERE + '/final.txt').read(), '--tools', '', '--setting-sources', '', '--strict-mcp-config', '--disable-slash-commands', '--no-session-persistence', '--output-format', 'json'],
                       input=prompt, capture_output=True, text=True, timeout=60, cwd=iso, preexec_fn=free)
    r = json.loads(p.stdout); s = r.get('result') or ''
    if r.get('is_error'): raise RuntimeError(s[:150])
    return json.JSONDecoder().raw_decode(s[s.index('{'):])[0]
def slot():
    """Waits for one of SLOTS, asleep and with nothing loaded."""
    t = time.time()
    while time.time() - t < WAIT:
        h = lock('slot', SLOTS)
        if h: return h
        time.sleep(.3)
def work(d, f):
    import judge as J
    t = time.time(); name, i = d['tool_name'], d.get('tool_input') or {}; b = J.brief(name, i)
    def note(**k): log(d, step=b, **k, sec=round(time.time() - t, 1))
    try:
        h = slot(); why = short() if h else 'queue'  # first of all: whatever follows reads files
        if why: return note(result='unchecked: ' + why)
        if ordered(d): return note(result='lifted by the key word')
        L = history(d)
        if not L.talk: return note(result='no owner messages in this session')
        act = J.acts(name, i, L.acts, d.get('cwd'))
        if name in RUNS: act = J.runs(L.runs) + act; e = ['model: a paid agent is started: ' + b]
        else: e = J.changes(act)
        if not e: return note(result='pass' if e == [] else 'unchecked: Spark')
        why = short()
        if why: return note(result='unchecked: ' + why, changes=e[:6])
        s = sonnet(L.prompt() + '\n\n' + act + '\n\nCHANGES THE FIRST READER SAW:\n' + '\n'.join('- ' + x for x in e)); stop = s.get('decision') == 'STOP'
        note(result='STOP' if stop else 'pass by Sonnet', changes=e[:6], change=s.get('change'), why=s.get('why'))
        if stop:
            json.dump({'brief': b, 'change': s.get('change') or e[0], 'why': s.get('why') or ''}, open(f + '.tmp', 'w'), ensure_ascii=False); os.rename(f + '.tmp', f + '.stop')
    except Exception as x: note(result='unchecked: %s %s' % (type(x).__name__, str(x)[:120]))
def end(d):
    """After the last word of a turn: waits in the background for the checks still running, wakes the agent only if one of them says stop."""
    k = key(d) + '.'; t = time.time()
    def running():
        for f in ls(k, '.job'):
            try:
                if time.time() - os.path.getmtime(f) < LIFE + 5: return True  # older = left by a crash
            except OSError: pass
    while running() and not ls(k, '.stop') and time.time() - t < 80: time.sleep(.5)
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
