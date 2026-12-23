#!/usr/bin/env python3
"""PreToolUse hook (Edit|Write|MultiEdit|NotebookEdit|Bash): work/ placement + protected people.

1. Protected people. `protected_people` in .claude/os.config.json lists people who get a
   deliverable only when the founder asks for one in that prompt (an advisor, an investor).
   Each entry is {"name", "tokens", "folders"}; `folders` defaults to ["work/relations/"].
   Tokens match whole words, any case. These ask the founder to confirm:
   - a write to a work/ file whose name holds a token
   - a write of a document (pdf, docx, md, ...) named after the person outside work/ and wiki/
   - a write under one of the person's folders whose new text mentions them
   - a Bash command that runs a script named after them, or whose write target is named after
     them (redirect, tee, cp/mv destination, -o/--output/--outdir/--print-to-pdf, sed -i file,
     converter output) or lies in one of their folders while the command mentions them
   Bash commands are tokenized (shlex), so quotes, $VARS, flags with values, wrappers (timeout,
   env, nohup) and `bash -c` do not hide a run. Reads (cat, grep, 2>/dev/null) stay silent.
   wiki/ pages about a person (entity, decisions) are not deliverables.

2. Kind-split placement. A new file created directly at work/<domain>/<file> (not README.md,
   .gitkeep, index.md) is denied: it belongs in reference/ or deliverables/ (ask which).
   work/research/ is exempt (reference corpus). Editing an existing root file is allowed.

Fails open: malformed input, a missing config or any error means no output and exit 0. The
placement rule needs no config, so it stays on.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
ANCHORS = {"README.md", ".gitkeep", "index.md", "INDEX.md"}
ROOT_EXEMPT_DOMAINS = {"research"}
CFG = None


def config():
    """(people, founder's first name). No people when the config is missing or invalid."""
    global CFG
    if CFG is None:
        try:
            sys.path.insert(0, str(ROOT / ".claude/state/scripts"))
            import os_config
            cfg, _error = os_config.load(ROOT)
            CFG = (os_config.protected_people(cfg), os_config.founder(cfg))
        except Exception:
            CFG = ([], "the founder")
    return CFG


def rel(path):
    """Path relative to the repo root; a path outside the repo stays absolute."""
    p = os.path.join(str(ROOT), os.path.expanduser(path.replace("\\", "/")))
    try:
        return Path(os.path.realpath(p)).relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return os.path.normpath(p)


def new_text(tool_input):
    parts = [tool_input.get(k) or "" for k in ("content", "new_string", "new_source")]
    for e in tool_input.get("edits") or []:
        if isinstance(e, dict):
            parts.append(e.get("new_string") or "")
    return "\n".join(p for p in parts if isinstance(p, str))


def out(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))


def person_reason(person, detail):
    who = config()[1]
    return (f"Deliverable for {person['name']}, a protected person: AGENTS.md allows one only when {who} asked "
            f"for it in this prompt. {who[0].upper() + who[1:]}, approve only if you asked for this file. ({detail})")


def check_file(tool, tool_input):
    fp = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    if not fp:
        return
    r = rel(fp)
    name = r.rsplit("/", 1)[-1]
    for person in config()[0]:
        named = person["rx"].search(name)
        if r.startswith("work/"):
            hit = named
        else:
            hit = named and DELIVERABLE_EXT.search(name) and not r.startswith(("wiki/", ".claude/", "tasks/"))
        if hit or (r.startswith(person["folders"]) and person["rx"].search(new_text(tool_input))):
            out("ask", person_reason(person, r))
            return
    if not r.startswith("work/"):
        return
    parts = r.split("/")
    if (tool == "Write" and len(parts) == 3 and parts[1] not in ROOT_EXEMPT_DOMAINS
            and name not in ANCHORS and not (ROOT / r).exists()):
        out("deny", f"New doc at bare work/{parts[1]}/ root. Kind-split rule (AGENTS.md): ask the founder "
                    f"\"deliverable or reference?\", then write it to work/{parts[1]}/reference/ or "
                    f"work/{parts[1]}/deliverables/.")


DELIVERABLE_EXT = re.compile(r"\.(pdf|docx?|pptx?|xlsx?|html?|md|txt|csv|png|jpe?g|odt)$", re.I)
SCRIPT_EXT = re.compile(r"\.(py|sh|bash|zsh|js|mjs|cjs|ts|rb|pl)$", re.I)
INTERP = re.compile(r"^(python[\d.]*|pypy[\d.]*|node|bash|sh|zsh|dash|ruby|perl|deno|bun|tsx|ts-node|uv|poetry|pipenv)$")
SHELLS = {"bash", "sh", "zsh", "dash"}
WRAPPERS = {"env", "nohup", "time", "sudo", "nice", "exec", "command", "xargs", "stdbuf"}
SEPARATORS = {";", "&&", "||", "|", "&", "|&", "(", ")", ";;"}
REDIRECTS = {">", ">>", ">|", "&>", "&>>"}
COPY_LIKE = {"cp", "mv", "install", "rsync", "ln"}
LAST_ARG_OUT = {"weasyprint", "wkhtmltopdf"}
OUT_FLAGS = {"-o", "--output", "--outdir", "--out", "--print-to-pdf", "--output-file", "--outfile"}
PY_WRITE = re.compile(r"(\.write_text|\.write_bytes|\bopen\([^)]*['\"][wa]b?['\"])")


def _tokens(cmd):
    """shlex tokens with shell operators split out; newlines become ';'. None if unparseable."""
    try:
        lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return None


def _segments(tokens):
    seg = []
    for t in tokens:
        if t in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def _base(p):
    return os.path.basename(p.rstrip("/"))


def _strip_wrappers(argv):
    i = 0
    while i < len(argv):
        w = argv[i]
        if re.fullmatch(r"[A-Za-z_]\w*=.*", w):
            i += 1
        elif w in WRAPPERS:
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 2 if argv[i] in ("-n", "-u", "-i", "-o", "-e") and w in ("nice", "stdbuf", "sudo") else 1
        elif w == "timeout":
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 1
            i += 1  # the duration
        else:
            break
    return argv[i:]


def _write_targets(argv, redirect_targets):
    targets = list(redirect_targets)
    if not argv:
        return targets
    cmd0 = _base(argv[0])
    args = argv[1:]
    plain = [a for a in args if not a.startswith("-")]
    if cmd0 == "tee":
        targets += plain
    elif cmd0 in COPY_LIKE and plain:
        targets.append(plain[-1])
    elif cmd0 == "git" and args[:1] == ["mv"] and len(plain) >= 2:
        targets.append(plain[-1])
    elif cmd0 == "sed" and any(a == "-i" or a.startswith("-i") or a == "--in-place" for a in args):
        files = plain[1:] if not any(a in ("-e", "--expression") for a in args) else plain
        targets += files
    elif cmd0 in LAST_ARG_OUT and plain:
        targets.append(plain[-1])
    for i, a in enumerate(args):
        flag, eq, val = a.partition("=")
        if flag in OUT_FLAGS:
            if eq:
                targets.append(val)
            elif i + 1 < len(args):
                targets.append(args[i + 1])
    return targets


def _resolve(base, t):
    t = os.path.expanduser(os.path.expandvars(t.replace("$CLAUDE_PROJECT_DIR", str(ROOT))
                                                .replace("${CLAUDE_PROJECT_DIR}", str(ROOT))))
    p = os.path.normpath(os.path.join(base, t))
    try:
        return Path(p).relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        try:
            return Path(p).relative_to(ROOT).as_posix()
        except ValueError:
            return p


def bash_reason(cmd, person, cwd=None, depth=0):
    """Why this Bash command makes or runs a deliverable for this person, else None."""
    rx = person["rx"]
    if not rx.search(cmd) or depth > 2:
        return None
    tokens = _tokens(cmd)
    if tokens is None:
        tokens = cmd.replace("\n", " ; ").split()
    base = cwd or str(ROOT)
    for seg in _segments(tokens):
        argv, redir = [], []
        i = 0
        while i < len(seg):
            t = seg[i]
            if t in REDIRECTS or t.endswith(">") and t.rstrip(">") in ("", "&") and t:
                if argv and argv[-1].isdigit():
                    argv.pop()
                if i + 1 < len(seg):
                    redir.append(seg[i + 1])
                i += 2
                continue
            if t in (">&", "<", "<<", "<<<", "<&"):
                if argv and argv[-1].isdigit() and t == ">&":
                    argv.pop()
                i += 2
                continue
            argv.append(t)
            i += 1
        argv = _strip_wrappers(argv)
        if argv and argv[0] == "cd":
            if len(argv) > 1:
                base = os.path.normpath(os.path.join(base, os.path.expanduser(
                    os.path.expandvars(argv[1].replace("$CLAUDE_PROJECT_DIR", str(ROOT))))))
            continue
        if argv:
            cmd0 = _base(argv[0])
            if rx.search(cmd0) and not cmd0.startswith("-"):
                return f"Bash runs a script named after them: {argv[0][:80]}"
            if INTERP.match(cmd0):
                if cmd0 in SHELLS and "-c" in argv[1:]:
                    k = argv.index("-c", 1)
                    if k + 1 < len(argv):
                        inner = bash_reason(argv[k + 1], person, base, depth + 1)
                        if inner:
                            return inner
                for a in argv[1:]:
                    if not a.startswith("-") and rx.search(_base(a)) and SCRIPT_EXT.search(a):
                        return f"Bash runs a script named after them: {a[:80]}"
        for t in _write_targets(argv, redir):
            r = _resolve(base, t)
            if r.startswith("wiki/") or r in ("/dev/null", "/dev/stdout", "/dev/stderr"):
                continue
            if rx.search(_base(r)) and (r.startswith("work/") or DELIVERABLE_EXT.search(r)
                                             or not os.path.splitext(r)[1]):
                return f"Bash writes a file named after them: {r[:80]}"
            if r.startswith(person["folders"]):
                return f"Bash writes {r[:80]} and the command names them"
    if PY_WRITE.search(cmd):
        for m in re.finditer(r"[\w./~$-]+", cmd):
            r = _resolve(base, m.group(0))
            if rx.search(_base(r)) and not r.startswith("wiki/") and DELIVERABLE_EXT.search(r):
                return f"Bash code writes a file named after them: {r[:80]}"
    return None


def check_bash(cmd, cwd=None):
    for person in config()[0]:
        reason = bash_reason(cmd, person, cwd)
        if reason:
            out("ask", person_reason(person, reason))
            return


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except Exception:
        return
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    if not isinstance(ti, dict):
        return
    if tool == "Bash":
        check_bash(ti.get("command") or "", data.get("cwd") if isinstance(data.get("cwd"), str) else None)
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        check_file(tool, ti)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
