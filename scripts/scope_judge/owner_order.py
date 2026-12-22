#!/usr/bin/env python3
"""Owner's key word (2026-12-21): the word below, in capitals, in his own message lifts the bans of the hooks for the work he ordered in it.
Only messages typed by the human count: tool results, task notifications, summaries and pasted blocks do not. It lasts until his next
request (messages he adds while the work is running do not end it). As a program: hook JSON on stdin, exit code 0 = ordered."""
import json, re, sys
WORD = re.compile(r'(?<!\w)(?<!НЕ )(?<!не )ПРИКАЗ(?!\w)')
PASTED = re.compile(r'<(pasted_content|system-reminder|ide_selection|ide_opened_file)\b.*?</\1[^>]*>', re.S)
def texts(c): return c if isinstance(c, str) else '\n'.join(b.get('text') or '' for b in c or [] if isinstance(b, dict) and b.get('type') == 'text')
def back(path, block=1 << 20):
    """Lines from the end, block by block. Never load a session log whole: 138 MB of it took down the server (2026-12-22)."""
    with open(path, 'rb') as f:
        pos = f.seek(0, 2); rest = []
        while pos > 0:
            n = min(block, pos); pos -= n; f.seek(pos); parts = f.read(n).split(b'\n')
            if len(parts) == 1: rest.insert(0, parts[0]); continue
            yield parts[-1] + b''.join(rest)
            yield from reversed(parts[1:-1])
            rest = [parts[0]]
        yield b''.join(rest)
def ordered(transcript):
    try: return find(transcript)
    except (OSError, TypeError): return False
def find(transcript):
    for l in back(transcript):
        if b'"human"' not in l: continue
        l = l.decode('utf-8', 'ignore')
        try: o = json.loads(l)
        except ValueError: continue
        if not isinstance(o, dict): continue
        a = o.get('attachment') or {}; first = o.get('type') == 'user' and (o.get('origin') or {}).get('kind') == 'human'
        added = a.get('type') == 'queued_command' and (a.get('origin') or {}).get('kind') == 'human'
        if not first and not added: continue
        if WORD.search(PASTED.sub('', texts(o['message'].get('content') if first else a.get('prompt')))): return True
        if first: return False
    return False
if __name__ == '__main__':
    try: ok = ordered(json.load(sys.stdin).get('transcript_path'))
    except Exception: ok = False
    sys.exit(0 if ok else 1)
