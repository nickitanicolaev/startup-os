#!/usr/bin/env python3
"""Dispatcher for this startup's own hooks: .claude/hooks/local_<name>.py.

settings.json and the OS hooks are synced from startup-os. To add a hook of your own, drop a
file named local_<name>.py here. It gets the same JSON on stdin as any Claude Code hook and
answers the same way. No settings change is needed.

A header line limits when it runs (default: every event this dispatcher is registered for):
    # os-hook: PreToolUse Write|Edit
The second word is a regular expression matched against the whole tool name.

Answers are combined: deny beats ask, ask beats allow, and context lines are joined. Exit
code 2 counts as a deny with stderr as the reason. A hook that crashes or runs longer than
10 seconds is skipped and named on stderr.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
HEADER = re.compile(r"^#\s*os-hook:\s*(\w+)(?:\s+(\S+))?\s*$", re.M)
RANK = {"allow": 1, "ask": 2, "deny": 3}
TIMEOUT = 10


def wanted(path, event, tool):
    rules = HEADER.findall(path.read_text(encoding="utf-8", errors="replace")[:4000])
    return not rules or any(ev == event and (not rx or re.fullmatch(rx, tool)) for ev, rx in rules)


def main():
    hooks = sorted(p for p in HOOKS.glob("local_*.py") if p.name != Path(__file__).name)
    if not hooks:
        return
    raw = sys.stdin.buffer.read()
    data = json.loads(raw.decode("utf-8", "replace"))
    event, tool = data.get("hook_event_name") or "", data.get("tool_name") or ""
    decision, reasons, context, toast = None, [], [], []
    for h in hooks:
        try:
            if not wanted(h, event, tool):
                continue
            p = subprocess.run([sys.executable, str(h)], input=raw, capture_output=True, timeout=TIMEOUT)
            text = p.stdout.decode("utf-8", "replace").strip()
            if p.returncode == 2:
                res = {"hookSpecificOutput": {"permissionDecision": "deny",
                                              "permissionDecisionReason": p.stderr.decode("utf-8", "replace").strip()}}
            elif p.returncode:
                raise RuntimeError(f"exit {p.returncode}")
            else:
                res = json.loads(text) if text.startswith("{") else {}
                if text and not res:
                    context.append(text)
            out = res.get("hookSpecificOutput") or {}
            d = out.get("permissionDecision")
            if d in RANK:
                if RANK[d] > RANK.get(decision, 0):
                    decision, reasons = d, []
                if d == decision:
                    reasons.append(out.get("permissionDecisionReason") or h.name)
            if out.get("additionalContext"):
                context.append(out["additionalContext"])
            if res.get("systemMessage"):
                toast.append(res["systemMessage"])
        except Exception as e:
            print(f"local_hooks: {h.name} skipped ({type(e).__name__}: {e})", file=sys.stderr)
    if event == "PostToolUse" and decision == "deny":
        print(json.dumps({"decision": "block", "reason": " ".join(reasons)}))
        return
    out = {}
    if decision and event == "PreToolUse":
        out = {"permissionDecision": decision, "permissionDecisionReason": " ".join(reasons)}
    if context:
        out["additionalContext"] = "\n".join(context)
    if out or toast:
        res = {"hookSpecificOutput": {"hookEventName": event, **out}} if out else {}
        if toast:
            res["systemMessage"] = "\n".join(toast)
        print(json.dumps(res))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"local_hooks: {type(e).__name__}: {e}", file=sys.stderr)
    sys.exit(0)
