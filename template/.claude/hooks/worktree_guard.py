#!/usr/bin/env python3
"""SessionStart hook: hooks heartbeat + warn if cwd is inside .claude/worktrees/.

1. Heartbeat. Records this session id in .claude/state/hooks_heartbeat.json (gitignored,
   newest 20 sessions). health_check.py `hooks-live` reads it: no heartbeat for the running
   session means this repo's .claude/settings.json hooks did not load. That happens when a
   session runs from outside the repo, e.g. a cloud session with two repositories attached.
   Prints nothing for the heartbeat; any error is ignored.

2. Worktree warning. The founder reads files in the main checkout while the agent works.
   Files written in a linked worktree do not show up there. On detection, show a message and
   add context for the agent.

Always exits 0.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HEARTBEAT = REPO / ".claude/state/hooks_heartbeat.json"
KEEP = 20


def write_heartbeat(payload):
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))[:80]
    if not sid:
        return
    try:
        data = json.loads(HEARTBEAT.read_text(encoding="utf-8"))
        sessions = data.get("sessions") if isinstance(data.get("sessions"), dict) else {}
    except (OSError, ValueError, AttributeError):
        sessions = {}
    sessions[sid] = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                     "source": str(payload.get("source") or "")[:20],
                     "cwd": os.getcwd()}
    newest = sorted(sessions.items(), key=lambda kv: str((kv[1] or {}).get("ts", "")), reverse=True)[:KEEP]
    HEARTBEAT.parent.mkdir(parents=True, exist_ok=True)
    tmp = HEARTBEAT.with_name(HEARTBEAT.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"sessions": dict(newest)}, indent=1), encoding="utf-8")
    os.replace(tmp, HEARTBEAT)


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        if isinstance(payload, dict):
            write_heartbeat(payload)
    except Exception:
        pass

    cwd = os.getcwd().replace("\\", "/")
    if re.search(r'\.claude/worktrees(/|$)', cwd):
        print(json.dumps({
            "systemMessage": (
                "WARN: this session started in a worktree. Work from the main checkout instead."
            ),
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": (
                    f"You started in {cwd} which is under .claude/worktrees/. "
                    "Commit any work to the worktree branch and push it, then use "
                    "absolute paths in the main checkout for the rest of the session: "
                    "the founder reads files there while you work, so files in a "
                    "worktree stay out of sight. Say this in your first message."
                ),
            }
        }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
