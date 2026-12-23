#!/usr/bin/env python3
"""PostToolUse hook (Write): remind the agent to register a new work/ artifact.

When the agent creates a file under work/, the wiki needs a pointer page
(wiki/pointers/<slug>-status.md) so it never lags the artifact. This hook writes nothing
itself, because the title and intent need judgment. It reminds the agent to run /register.

Scope:
- Fires on Write to work/** of this repository. Edits to existing files do not register.
- READMEs, index files, dotfiles and work/research/ (reference corpus) are skipped.

Advisory only: registration adds a page, it is not a guardrail. A repeated reminder is
harmless, since /register stops when a pointer exists.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        # Malformed payload — never block, this is advisory only.
        sys.exit(0)

    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {}) or {}
    file_path = tool_input.get("file_path", "") or ""

    # Only Write (file creation). Edit/MultiEdit to existing files do not register.
    if tool != "Write":
        sys.exit(0)

    # Only this repository's work/ artifacts.
    full = os.path.join(str(ROOT), os.path.expanduser(file_path.replace("\\", "/")))
    try:
        norm = Path(os.path.realpath(full)).relative_to(ROOT).as_posix()
    except ValueError:
        sys.exit(0)
    if not norm.startswith("work/"):
        sys.exit(0)

    # Skip the work/ index + READMEs + dotfiles (not deliverables).
    tail = norm.rsplit("/", 1)[-1]
    if tail.startswith(".") or tail in ("README.md", "index.md", "INDEX.md"):
        sys.exit(0)

    # Pointer-exempt: a reference corpus, not an authored deliverable (wiki/AGENTS.md §7).
    if norm.startswith("work/research/"):
        sys.exit(0)

    # systemMessage is the toast the founder sees; additionalContext is what the agent reads.
    is_deliverable = (
        "/deliverables/" in norm
        and "/deliverables/done/" not in norm
    )
    task_gate = (
        " Then /register Step 3: ask once \"Task + deadline for this doc, or none?\" "
        "On a task: create it with tracker.py first, then add a checkbox on the doc (a calendar "
        "event only when ceremony.calendar is on in .claude/os.config.json). Do not invent tasks."
        if is_deliverable
        else ""
    )
    msg = (
        f"work/ artifact created: {norm}\n"
        f"Run /register: python3 {ROOT}/.claude/state/scripts/register_pointer.py "
        f"{norm} --title \"...\" --intent \"...\" (descriptive, NO conclusions). "
        f"Skip if already registered."
        f"{task_gate}"
    )
    print(json.dumps({
        "systemMessage": msg,
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": msg,
        },
    }))
    sys.exit(0)


if __name__ == "__main__":
    main()
