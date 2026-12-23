#!/usr/bin/env python3
"""PreToolUse guard (Edit|Write|MultiEdit|NotebookEdit): the dev repo is read-only here.

The product code belongs to its developers. This workspace reads it for context and never
writes to it. The repo is `dev_repo` in .claude/os.config.json; null turns this guard off.

A path is denied when it lies in the dev repo's checkout: a known location (next to this
repo, in the home folder, $OS_DEV_REPO), or any checkout whose origin URL is the configured
owner/name. Symlinks are resolved, so a link into the dev repo is denied too.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / ".claude/state/scripts"))


def main():
    import os_config
    data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    dev = os_config.dev_repo(os_config.load(ROOT)[0])
    if not dev:
        return
    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path") or ""
    if not isinstance(path, str) or not path:
        return
    path = os.path.expanduser(path)
    cwd = data.get("cwd")
    bases = [str(ROOT)] + ([cwd] if isinstance(cwd, str) and os.path.isabs(cwd) else [])
    roots = os_config.dev_roots(ROOT, dev)
    if any(os_config.in_dev_repo(os.path.join(b, path), dev, roots) for b in bases):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                f"The {dev['name']} dev repo is read-only from this workspace: its developers own that code. "
                "Tell the founder what you noticed instead of editing."),
        }}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
