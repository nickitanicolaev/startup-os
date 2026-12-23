#!/usr/bin/env python3
"""PreToolUse guard (Edit|Write|MultiEdit|NotebookEdit): block file writes to raw/.

raw/ is the immutable source layer. The agent reads it and never writes it, so every wiki
claim can be traced to a source nobody rewrote. The founder adds sources by hand.

Only this repository's own raw/ folder is guarded: a path is resolved (from the hook's cwd,
symlinks followed) and compared with the repo root, so work/x/raw/ is not caught.

Carve-outs, each needing a fresh confirmation sentinel:
- raw/pm-notes/<file>.md: notes the founder dictates during a session
- raw/README.md: the index of this layer, not source content

Sentinel `.claude/state/pm_confirmed_raw_write.json` (under the repo root):
    {"target": "raw/pm-notes/<YYYY-MM-DD>-<slug>.md",
     "pm_confirmed_at": "<YYYY-MM-DD HH:MM>",
     "purpose": "<one line>"}
- `target` must name the exact file being written.
- It is valid for 5 minutes. The agent deletes it after one write, so each save needs a new yes.
- Writing the sentinel itself is allowed.
"""
import json
import os
import re
import sys
from pathlib import Path
from time import time

ROOT = Path(__file__).resolve().parents[2]
SENTINEL = ROOT / ".claude/state/pm_confirmed_raw_write.json"
SENTINEL_TTL_SECONDS = 5 * 60
CARVE_OUT = re.compile(r"raw/pm-notes/[^/]+\.md|raw/README\.md")


def repo_paths(path, cwd):
    """The path relative to the repo root: as written, and with symlinks resolved."""
    p = os.path.expanduser(path.replace("\\", "/"))
    p = os.path.normpath(os.path.join(cwd or str(ROOT), p))
    out = set()
    for cand in (p, os.path.realpath(p)):
        try:
            out.add(Path(cand).relative_to(ROOT).as_posix())
        except ValueError:
            pass
    return out


def sentinel_authorizes(rels):
    """True when a fresh sentinel names exactly this carved-out file."""
    try:
        if time() - SENTINEL.stat().st_mtime > SENTINEL_TTL_SECONDS:
            return False
        target = json.loads(SENTINEL.read_text(encoding="utf-8")).get("target") or ""
    except (OSError, ValueError, AttributeError):
        return False
    target = os.path.normpath(target.replace("\\", "/"))
    if os.path.isabs(target):
        try:
            target = Path(target).relative_to(ROOT).as_posix()
        except ValueError:
            return False
    return bool(CARVE_OUT.fullmatch(target)) and rels == {target}


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
        ti = data.get("tool_input") or {}
        path = ti.get("file_path") or ti.get("notebook_path") or ""
        cwd = data.get("cwd")
    except Exception:
        return
    if not isinstance(path, str) or not path:
        return
    rels = repo_paths(path, cwd if isinstance(cwd, str) and os.path.isabs(cwd) else None)
    # A relative path is also read from the repo root, whatever the cwd says.
    if not os.path.isabs(os.path.expanduser(path)):
        rels |= repo_paths(path, None)
    hits = {r for r in rels if r == "raw" or r.startswith("raw/")}
    if not hits or sentinel_authorizes(hits):
        return
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": (
            "raw/ is the immutable source layer: the agent reads it and never writes it. Ask the founder to "
            "add the source file by hand, then run /ingest to bring it into the wiki. See raw/README.md. "
            "Two exceptions, raw/pm-notes/<file>.md and raw/README.md, need a fresh "
            ".claude/state/pm_confirmed_raw_write.json whose `target` names the exact file (valid 5 minutes)."),
    }}))


if __name__ == "__main__":
    main()
    sys.exit(0)
