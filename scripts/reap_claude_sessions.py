#!/usr/bin/env python3
"""Reap abandoned Claude Code (VS Code extension) sessions on this VM.

Every chat tab of the Claude Code extension runs its own `claude` process.
Closing or archiving the tab in the local VS Code does not stop it, so idle
processes pile up (32 of them on 2026-12-18) until the 8 GB VM swaps to death
and takes the production site with it. The "archived" flag lives in the local
VS Code, the server cannot see it, so an archived session is detected the only
way possible here: it stays idle forever.

Source of truth: ~/.claude/sessions/<pid>.json (pid, procStart, status,
updatedAt), written by every running claude process.

A session is killed when ALL of these hold:
  * the pid is alive, its /proc starttime equals procStart (no pid reuse),
    and its cmdline is the extension's bundled `claude` binary;
  * status == "idle" (busy/waiting sessions are never touched);
  * it is not doing background work: no descendant processes and no CPU
    growth of the process tree since the previous run (a session with
    children is only killed after CHILDREN_MAX_IDLE);
  * one of:
      - idle longer than IDLE_MAX, or
      - MemAvailable < LOW_MEM and idle longer than LOW_MEM_IDLE, or
      - more than MAX_SESSIONS alive (oldest idle go first).
The most recently active session is never killed by the low-memory or the
count rules.

Run from www-data cron every 5 minutes. --dry-run prints decisions only.
"""

import argparse
import glob
import json
import os
import signal
import sys
import time

# REAPER_BASE overrides ~/.claude (tests only)
BASE = os.environ.get("REAPER_BASE") or os.path.join(os.path.expanduser("~"), ".claude")
SESSIONS_DIR = os.path.join(BASE, "sessions")
STATE_FILE = os.path.join(BASE, "reaper-state.json")
LOG_FILE = os.path.join(BASE, "reaper.log")
LOG_MAX_BYTES = 1024 * 1024

BINARY_MARK = "/.vscode-server/extensions/anthropic.claude-code-"

IDLE_MAX = 2 * 3600            # plain idle timeout
LOW_MEM = 1536 * 1024          # kB of MemAvailable that counts as pressure
LOW_MEM_IDLE = 15 * 60         # idle timeout under memory pressure
MAX_SESSIONS = 6               # hard cap of live sessions
CHILDREN_MAX_IDLE = 24 * 3600  # idle session with live children (hung bg job)
CPU_ACTIVE_TICKS = 300         # tree CPU growth (1/100 s) that means "working"
BUSY_WARN = 6 * 3600           # log sessions busy for longer than this
TERM_WAIT = 10                 # seconds between SIGTERM and SIGKILL

CLK_TCK = os.sysconf("SC_CLK_TCK")


def log(msg, dry):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + ("[dry] " if dry else "") + msg
    print(line)
    if dry:
        return
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > LOG_MAX_BYTES:
            os.replace(LOG_FILE, LOG_FILE + ".1")
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def read_stat(pid):
    """Return (ppid, utime+stime, starttime) or None."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            data = f.read()
    except OSError:
        return None
    # comm may contain spaces/parens: split after the last ')'
    rest = data[data.rfind(")") + 2:].split()
    # rest[0] is field 3 (state); field N is rest[N-3]
    return int(rest[1]), int(rest[11]) + int(rest[12]), rest[19]


def is_zombie(pid):
    try:
        with open("/proc/%d/stat" % pid) as f:
            data = f.read()
    except OSError:
        return True
    return data[data.rfind(")") + 2:].split()[0] in ("Z", "X")


def read_cmdline(pid):
    try:
        with open("/proc/%d/cmdline" % pid, "rb") as f:
            return f.read().replace(b"\0", b" ").decode("utf-8", "replace")
    except OSError:
        return ""


def proc_table():
    """pid -> (ppid, cpu_ticks, starttime) for every visible process."""
    table = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            st = read_stat(int(d))
            if st:
                table[int(d)] = st
    return table


def descendants(root, table):
    children = {}
    for pid, (ppid, _, _) in table.items():
        children.setdefault(ppid, []).append(pid)
    out, stack = [], [root]
    while stack:
        for c in children.get(stack.pop(), []):
            out.append(c)
            stack.append(c)
    return out


def mem_available_kb():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
    return 0


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, STATE_FILE)


def kill_tree(pid, start, table, dry):
    """SIGTERM the session and its descendants, SIGKILL what survives."""
    victims = [(pid, start)] + [(p, table[p][2]) for p in descendants(pid, table)]
    if dry:
        return len(victims)

    def alive(p, s):
        st = read_stat(p)
        return st is not None and st[2] == s and not is_zombie(p)

    for p, s in victims:
        if alive(p, s):
            try:
                os.kill(p, signal.SIGTERM)
            except OSError:
                pass
    deadline = time.time() + TERM_WAIT
    while time.time() < deadline and any(alive(p, s) for p, s in victims):
        time.sleep(0.5)
    for p, s in victims:
        if alive(p, s):
            try:
                os.kill(p, signal.SIGKILL)
            except OSError:
                pass
    return len(victims)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    dry = args.dry_run

    now = time.time()
    table = proc_table()
    old_state = load_state()
    new_state = {}
    sessions = []

    for path in glob.glob(os.path.join(SESSIONS_DIR, "*.json")):
        try:
            with open(path) as f:
                d = json.load(f)
            pid = int(d["pid"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        st = table.get(pid)
        if st is None or st[2] != str(d.get("procStart")):
            continue  # dead or pid reused
        if BINARY_MARK not in read_cmdline(pid):
            continue
        kids = descendants(pid, table)
        tree_cpu = st[1] + sum(table[k][1] for k in kids if k in table)
        key = "%d:%s" % (pid, st[2])
        prev = old_state.get(key, {})
        last_active = prev.get("last_active", 0)
        if "cpu" in prev and tree_cpu - prev["cpu"] >= CPU_ACTIVE_TICKS:
            last_active = now
        new_state[key] = {"cpu": tree_cpu, "last_active": last_active}
        updated = (d.get("updatedAt") or d.get("startedAt") or 0) / 1000.0
        sessions.append({
            "pid": pid, "start": st[2], "status": d.get("status"),
            "name": d.get("name", ""), "sid": d.get("sessionId", "")[:8],
            "idle_for": now - max(updated, last_active),
            "kids": len(kids),
        })

    if not dry:
        save_state(new_state)

    mem = mem_available_kb()
    low_mem = mem < LOW_MEM
    # newest activity first; index 0 is protected from pressure/count rules
    sessions.sort(key=lambda s: s["idle_for"])
    newest = sessions[0]["pid"] if sessions else None

    def describe(s):
        return "pid=%d sid=%s idle=%dm kids=%d name=%r" % (
            s["pid"], s["sid"], s["idle_for"] // 60, s["kids"], s["name"])

    to_kill = []
    for s in sessions:
        if s["status"] != "idle":
            if s["status"] == "busy" and s["idle_for"] > BUSY_WARN:
                log("WARN long busy " + describe(s), dry)
            continue
        if s["kids"]:
            if s["idle_for"] > CHILDREN_MAX_IDLE:
                to_kill.append((s, "idle>%dh with children" % (CHILDREN_MAX_IDLE // 3600)))
            continue
        if s["idle_for"] > IDLE_MAX:
            to_kill.append((s, "idle>%dh" % (IDLE_MAX // 3600)))
        elif low_mem and s["pid"] != newest and s["idle_for"] > LOW_MEM_IDLE:
            to_kill.append((s, "low memory (MemAvailable %d MB)" % (mem // 1024)))

    survivors = len(sessions) - len(to_kill)
    chosen = {s["pid"] for s, _ in to_kill}
    for s in reversed(sessions):  # oldest idle first
        if survivors <= MAX_SESSIONS:
            break
        if (s["pid"] in chosen or s["pid"] == newest or s["status"] != "idle"
                or s["kids"]):
            continue
        to_kill.append((s, "over limit of %d sessions" % MAX_SESSIONS))
        chosen.add(s["pid"])
        survivors -= 1

    for s, reason in to_kill:
        n = kill_tree(s["pid"], s["start"], table, dry)
        log("KILL %s procs=%d reason=%s" % (describe(s), n, reason), dry)

    if dry:
        log("sessions alive=%d to_kill=%d MemAvailable=%d MB" % (
            len(sessions), len(to_kill), mem // 1024), dry)
        for s in sessions:
            log("  %s status=%s" % (describe(s), s["status"]), dry)
    return 0


if __name__ == "__main__":
    sys.exit(main())
