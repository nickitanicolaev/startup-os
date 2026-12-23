#!/usr/bin/env python3
"""PreToolUse guard: while a ritual's subagent runs, only its declared files may change.

A skill writes `.claude/state/subagent_active.json` before it launches its subagent and
removes it when the subagent returns:
    {"skill": "hello",
     "started_at": "<YYYY-MM-DD HH:MM>",
     "authorized_writes": ["wiki/states/*.md"]}

While that file is present and younger than 30 minutes, this hook denies:
- Write/Edit/MultiEdit/NotebookEdit on any path outside `authorized_writes` (paths relative
  to the repo root, fnmatch globs). A missing or empty list means read-only.
- Writes to a task tracker, on any account: MCP tools whose name holds a write verb and a
  tracker object (an issue, a task, a comment, ...), and tracker.py/tasks.py write commands.
  When `authorized_writes` covers `tasks/`, the tracker.py/tasks.py commands are allowed.
- git write commands. Only the main agent commits.

Older than 30 minutes means the skill stopped without cleaning up, so the file is ignored.
Clean up by hand with `rm .claude/state/subagent_active.json`.

Why a hook: telling a subagent "read-only" in its prompt is not enough. It may act on a gap
it sees. A check at the tool call is the only guarantee.
"""
import fnmatch
import json
import os
import re
import sys
from pathlib import Path
from time import time

ROOT = Path(__file__).resolve().parents[2]
STATE_REL = ".claude/state/subagent_active.json"
STATE_FILE = ROOT / STATE_REL
STALE_THRESHOLD_SECONDS = 30 * 60

WRITE_VERBS = {"save", "create", "update", "delete", "remove", "add", "set", "edit", "archive", "unarchive",
               "move", "assign", "unassign", "close", "reopen", "resolve", "transition", "transfer", "duplicate",
               "write", "post", "put", "patch", "upsert", "bulk", "link", "unlink", "attach", "import"}
TRACKER_OBJECTS = {"issue", "issues", "task", "tasks", "subtask", "ticket", "tickets", "story", "epic", "item", "items",
                   "comment", "comments", "project", "projects", "initiative", "milestone", "milestones", "cycle",
                   "cycles", "sprint", "module", "modules", "label", "labels", "attachment", "document", "card",
                   "board", "state", "status", "worklog", "intake", "relation", "dependency", "view", "property"}
TRACKER_CLI = re.compile(r"\btracker\.py\b[^|;&\n]*?\s(create|update-status|set-due|link-doc|attach|cancel|confirm|drop|view\s+--write)\b"
                         r"|\btasks\.py\b[^|;&\n]*?\sassign\b")
GIT_WRITE_RE = re.compile(
    r"\bgit\s+(?:-[Cc]\s+\S+\s+|--?[\w-]+(?:=\S+)?\s+)*"
    r"(commit|push|add|merge|rebase|reset|restore|cherry-pick|tag|stash\s+drop)\b")
FILE_WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def rel(path, cwd):
    """Path relative to the repo root, or None when it lies outside."""
    p = os.path.expanduser(path.replace("\\", "/"))
    if not os.path.isabs(p):
        in_repo = isinstance(cwd, str) and (cwd == str(ROOT) or cwd.startswith(str(ROOT) + os.sep))
        p = os.path.join(cwd if in_repo else str(ROOT), p)
    try:
        return Path(os.path.realpath(p)).relative_to(ROOT).as_posix()
    except ValueError:
        return None


def is_state_file_op(tool, ti, cwd):
    """The sentinel's own create, edit and delete are allowed."""
    if tool in FILE_WRITE_TOOLS:
        return rel(ti.get("file_path") or ti.get("notebook_path") or "", cwd) == STATE_REL
    if tool == "Bash":
        cmd = (ti.get("command") or "").strip()
        return bool(re.fullmatch(r"(rm|del)\s+(-f\s+)?[\"']?[^\s;&|\"']*" + re.escape(STATE_REL) + r"[\"']?", cmd))
    return False


def active_state():
    try:
        if time() - STATE_FILE.stat().st_mtime > STALE_THRESHOLD_SECONDS:
            return None
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return state if isinstance(state, dict) else None
    except (OSError, ValueError):
        return None


def is_tracker_write(tool):
    """mcp__<server>__<tool>: a write verb plus a tracker object, whatever the server is called."""
    if not tool.startswith("mcp__"):
        return False
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", tool.rsplit("__", 1)[-1])
    words = set(re.split(r"[^a-z0-9]+", name.lower()))
    return bool(words & WRITE_VERBS and words & TRACKER_OBJECTS)


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    tool, ti, cwd = data.get("tool_name") or "", data.get("tool_input") or {}, data.get("cwd")
    state = active_state()
    if state is None or is_state_file_op(tool, ti, cwd):
        return
    skill = state.get("skill", "unknown")
    allowed = [a.replace("\\", "/") for a in state.get("authorized_writes") or [] if isinstance(a, str)]
    note = "Put the change you want in your `## Notes for main agent` section instead."

    if tool in FILE_WRITE_TOOLS:
        fp = ti.get("file_path") or ti.get("notebook_path") or "<unknown>"
        r = rel(fp, cwd)
        if r is not None and any(fnmatch.fnmatchcase(r, a) for a in allowed):
            return
        deny(f"Subagent active in /{skill}: writes outside its allowlist are blocked by subagent_scope_guard. "
             f"Attempted: {fp}. Allowed: {', '.join(allowed) or '(none, read-only)'}. {note}")
    elif is_tracker_write(tool):
        deny(f"Subagent active in /{skill}: task-tracker writes are blocked by subagent_scope_guard. {note}")
    elif tool == "Bash":
        cmd = ti.get("command") or ""
        if GIT_WRITE_RE.search(cmd):
            deny(f"Subagent active in /{skill}: git write commands are blocked by subagent_scope_guard. "
                 "Only the main agent commits and pushes.")
        elif TRACKER_CLI.search(cmd) and not any(a.startswith("tasks/") for a in allowed):
            deny(f"Subagent active in /{skill}: task-tracker writes are blocked by subagent_scope_guard. {note}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
