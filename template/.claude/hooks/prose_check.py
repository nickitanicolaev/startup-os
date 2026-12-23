#!/usr/bin/env python3
"""PostToolUse hook (Write|Edit|MultiEdit): advisory prose + length-budget warning.

After a write to a *.md file under wiki/ or work/, runs .claude/state/scripts/prose_lint.py on
it and, only when there are findings, adds <=4 lines to the agent's context (additionalContext,
no user toast). Budgets are soft caps (AGENTS.md "Length budgets"; rule 10): fix on sight,
stretch when a fact would drop. For wiki/index.md edits only the edited entries are checked.

Never blocks: the write already happened, and every failure path exits 0 silently.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_LINES = 4
sys.dont_write_bytecode = True


def load_lint():
    spec = importlib.util.spec_from_file_location("prose_lint", ROOT / ".claude/state/scripts/prose_lint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.REPO = ROOT
    return mod


def edited_index_lines(text, tool_input):
    """Line numbers of index.md lines that appear in the edit's new text."""
    chunks = []
    if tool_input.get("new_string"):
        chunks.append(tool_input["new_string"])
    for e in tool_input.get("edits") or []:
        if isinstance(e, dict) and e.get("new_string"):
            chunks.append(e["new_string"])
    wanted = {l.strip() for c in chunks for l in c.split("\n") if l.strip().startswith("- ")}
    return {i for i, l in enumerate(text.split("\n"), 1) if l.strip() in wanted}


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except Exception:
        return
    if payload.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
        return
    tool_input = payload.get("tool_input") or {}
    fp = (tool_input.get("file_path") or "").replace("\\", "/")
    if not fp.endswith(".md"):
        return
    try:
        relp = Path(fp).resolve().relative_to(ROOT.resolve()).as_posix()
    except (ValueError, OSError):
        return
    if not (relp.startswith("wiki/") or relp.startswith("work/")):
        return
    lint = load_lint()
    if relp.startswith(lint.SKIP_PREFIXES):
        return
    try:
        text = (ROOT / relp).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    index_lines = None
    if relp == "wiki/index.md" and payload.get("tool_name") != "Write":
        index_lines = edited_index_lines(text, tool_input)
        if not index_lines:
            return
    findings = lint.lint_text(relp, text, index_lines)
    if not findings:
        return
    lines = [m for _c, m in findings]
    shown = lines[:MAX_LINES]
    more = f" (+{len(lines) - MAX_LINES} more: prose_lint.py {relp})" if len(lines) > MAX_LINES else ""
    msg = (f"prose_check {relp}: " + " · ".join(shown) + more +
           ". Soft caps (AGENTS.md Length budgets): trim now if cheap; a needed fact may stretch the cap.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
