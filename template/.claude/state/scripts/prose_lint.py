#!/usr/bin/env python3
"""prose_lint.py: soft length budgets + prose-floor patterns for wiki/ and work/ markdown.

Usage:
  python3 .claude/state/scripts/prose_lint.py <file.md> [...] [--json] [--max N]
  python3 .claude/state/scripts/prose_lint.py --changed <git-ref>   # files changed vs ref (+ untracked)

READ-ONLY, no network. Budgets come from the AGENTS.md "Length budgets" table. They are soft
caps (prose floor rule 10): a finding fires only above budget x STRETCH (110%). Exit code is
always 0: this is advisory, never a gate. Used by .claude/hooks/prose_check.py (every write),
/goodbye (changed files) and CI (warnings only).

Checks:
  tldr       first paragraph block under "## TL;DR" > 40 words (any page)
  current    "## Current state" section of a state page > 300 words
  body       signal body > 400 / decision body > 800 words (TL;DR, Connections, Sources excluded)
  index      a wiki/index.md bullet > 25 words (only entries passed via --lines, else all)
  log        newest wiki/log.md entry > 60 words
  deliverable work/**/deliverables/ doc > 1,500 words before "## Appendix", or no summary in
             its first 5 non-heading lines (a TL;DR / Summary heading or a bold "Summary" line)
  banned     AGENTS.md rule 2 words outside quotes/code (domain allowlist applied)
  filler     filler / hedge openers from prose-discipline.md
  enum       inline (1)…(2) / (a)…(b) / "first, … second," chains in prose lines (rule 11)
  connector  em-dash or semicolon used as a prose connector in wiki/synthesis/ (rule 12)
  status     retired `status:` frontmatter field on a wiki page
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])

STRETCH = 1.10
BUDGET = {"tldr": 40, "current": 300, "signal": 400, "decision": 800,
          "index": 25, "log": 60, "deliverable": 1500}

BANNED = ["revolutionary", "seamless", "seamlessly", "game-changing", "game changer",
          "unlock", "unlocks", "unlocking", "leverage", "leverages", "leveraging",
          "robust", "elegant", "elegantly"]
# Domain terms that contain a banned word but are product/PM vocabulary, not marketing tics.
ALLOW = [r"unlock(ed|s|ing)? (a |the )?(account|contact|profile|credit)s?", r"leverage tier", r"leverage-tier", r"robust(ness)? check"]
FILLER = ["it's important to note", "it is important to note", "it's worth mentioning",
          "it is worth mentioning", "worth noting that", "notably,", "of note,", "importantly,",
          "in conclusion", "research suggests", "studies show", "needless to say",
          "at the end of the day"]
ENUM_RE = re.compile(r"(\((?:1|a|i)\)|\b(?:1|a)\))[^\n]{1,200}?(\((?:2|b|ii)\)|\b(?:2|b)\))"
                     # Word markers too ("first, ... second, ..."). "#1 ... #2" and semicolon chains
                     # are left out: nearly all hits are names ("Meeting #2") or ordinary clauses.
                     r"|(?:^|[\s(:;])first(?:ly)?[,:]\s[^\n]{1,200}?\bsecond(?:ly)?[,:]\s")
EMDASH_CONNECTOR = re.compile(r"\w\s+—\s+\w|\w—\w")
SEMICOLON_CONNECTOR = re.compile(r"[a-z\)]; [a-z]")
WORD_RE = re.compile(r"[A-Za-zÀ-ž0-9€$%][A-Za-zÀ-ž0-9€$%'’.,/-]*")
SKIP_PREFIXES = ("work/research/", "archive/", "raw/", "wiki/templates/")


def words(text):
    text = re.sub(r"`[^`]*`", " x ", text)                   # inline code = one token
    text = re.sub(r"\]\([^)]*\)", "]", text)                  # drop link targets
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    return len(WORD_RE.findall(text))


def split_frontmatter(text):
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[4:end], text[end + 4:].lstrip("\n")
    return "", text


def fm_value(fm, key):
    m = re.search(rf"^{key}:\s*(.+)$", fm, re.M)
    return m.group(1).strip().strip("'\"") if m else ""


def sections(body):
    """[(heading_text_lower, level, content)] for ##/### headings; content excludes sub-headings of same/higher level."""
    out, cur, lvl, buf = [], None, 0, []
    for line in body.split("\n"):
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m and len(m.group(1)) <= 2:
            if cur is not None:
                out.append((cur, lvl, "\n".join(buf)))
            cur, lvl, buf = m.group(2).strip().lower(), len(m.group(1)), []
        else:
            buf.append(line)
    if cur is not None:
        out.append((cur, lvl, "\n".join(buf)))
    return out


def strip_code(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    return re.sub(r"`[^`]*`", " ", text)


def prose_lines(text):
    """Lines that are prose: not tables, code, headings, frontmatter or blockquotes."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    for i, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if not s or s.startswith(("|", "#", ">", "<!--")):
            continue
        yield i, line


def first_block(content):
    paras = [p for p in re.split(r"\n\s*\n", content.strip()) if p.strip()]
    return paras[0] if paras else ""


def over(n, key):
    return n > BUDGET[key] * STRETCH


def rel(path):
    p = Path(path)
    try:
        return p.resolve().relative_to(REPO.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def lint_text(relpath, text, index_lines=None):
    """Return list of (check, message). relpath is repo-relative posix."""
    f = []
    fm, body = split_frontmatter(text)
    ptype = fm_value(fm, "type")
    secs = sections(body)

    if relpath == "wiki/index.md":
        for ln, line in enumerate(text.split("\n"), 1):
            if index_lines is not None and ln not in index_lines:
                continue
            if line.startswith("- ") and "](" in line:
                n = words(line[2:])
                if over(n, "index"):
                    f.append(("index", f"index entry L{ln} {n}w > {BUDGET['index']}w"))
        return f

    if relpath == "wiki/log.md":
        m = re.search(r"^## \[\d{4}-\d{2}-\d{2}\].*?$(.*?)(?=^## \[|\Z)", body, re.M | re.S)
        if m:
            n = words(m.group(0))
            if over(n, "log"):
                f.append(("log", f"newest log entry {n}w > {BUDGET['log']}w"))
        return f

    for name, _lvl, content in secs:
        if name.startswith("tl;dr") or name == "tldr":
            n = words(first_block(content))
            if over(n, "tldr"):
                f.append(("tldr", f"TL;DR {n}w > {BUDGET['tldr']}w"))
            break

    if ptype == "state" or relpath.startswith("wiki/states/"):
        for name, _lvl, content in secs:
            if name.startswith("current state"):
                n = words(strip_code(content))
                if over(n, "current"):
                    f.append(("current", f"§Current state {n}w > {BUDGET['current']}w"))
                break

    if ptype in ("signal", "decision"):
        skip = ("tl;dr", "tldr", "connections", "sources")
        n = sum(words(strip_code(c)) for name, _l, c in secs if not name.startswith(skip))
        if over(n, ptype):
            f.append(("body", f"{ptype} body {n}w > {BUDGET[ptype]}w"))

    if relpath.startswith("work/") and "/deliverables/" in relpath and "/deliverables/done/" not in relpath:
        main = re.split(r"^##\s+appendix\b", body, flags=re.M | re.I)[0]
        n = words(strip_code(main))
        if over(n, "deliverable"):
            f.append(("deliverable", f"deliverable {n}w > {BUDGET['deliverable']}w (move detail under ## Appendix)"))
        head = [l for l in body.split("\n") if l.strip()][:8]
        has_summary = any(re.match(r"^#{1,3}\s*(tl;dr|summary|bluf)", l, re.I)
                          or re.match(r"^\s*(>\s*)?\*\*(tl;dr|summary|bluf)", l, re.I) for l in head)
        if not has_summary:
            f.append(("deliverable", "no summary block in the first lines (TL;DR / Summary)"))

    if relpath.startswith("wiki/") and re.search(r"^status:", fm, re.M):
        f.append(("status", "retired `status:` frontmatter field (use the type's own *_status field)"))

    banned_hits, filler_hits, enum_hits, conn_hits = [], [], [], []
    is_synth = relpath.startswith("wiki/synthesis/")
    for ln, line in prose_lines(body):
        low = strip_code(line).lower()
        low_q = re.sub(r"[\"“][^\"”]*[\"”]", " ", low)        # ignore quoted material
        for a in ALLOW:
            low_q = re.sub(a, " ", low_q)
        for w in BANNED:
            if re.search(rf"\b{re.escape(w)}\b", low_q):
                banned_hits.append(f"'{w}' L{ln}")
        for p in FILLER:
            if p in low_q:
                filler_hits.append(f"'{p.rstrip(',')}' L{ln}")
        if ENUM_RE.search(low):
            enum_hits.append(f"L{ln}")
        if is_synth and (EMDASH_CONNECTOR.search(line) or SEMICOLON_CONNECTOR.search(strip_code(line))):
            conn_hits.append(f"L{ln}")
    if banned_hits:
        f.append(("banned", "banned word " + ", ".join(banned_hits[:3]) + (" …" if len(banned_hits) > 3 else "")))
    if filler_hits:
        f.append(("filler", "filler " + ", ".join(filler_hits[:3])))
    if enum_hits:
        f.append(("enum", "inline enumeration, break to lines: " + ", ".join(enum_hits[:4])))
    if conn_hits:
        f.append(("connector", "em-dash/semicolon connector in synthesis: " + ", ".join(conn_hits[:4])))
    return f


def lint_file(path, index_lines=None):
    r = rel(path)
    if not r.endswith(".md") or r.startswith(SKIP_PREFIXES) or not (r.startswith("wiki/") or r.startswith("work/")):
        return r, []
    try:
        text = (REPO / r).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return r, []
    return r, lint_text(r, text, index_lines)


def changed_files(ref):
    out = set()
    for cmd in (["git", "-C", str(REPO), "diff", "--name-only", ref, "--"],
                ["git", "-C", str(REPO), "ls-files", "--others", "--exclude-standard"]):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            out.update(l.strip() for l in res.stdout.splitlines() if l.strip())
        except (OSError, subprocess.SubprocessError):
            pass
    return sorted(p for p in out if p.endswith(".md") and (REPO / p).exists())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--changed", metavar="REF")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max", type=int, default=40, help="max lines printed")
    a = ap.parse_args(argv)
    files = list(a.files)
    if a.changed:
        files += changed_files(a.changed)
    results = {}
    for p in files:
        r, f = lint_file(p)
        if f:
            results[r] = f
    if a.json:
        print(json.dumps({k: [{"check": c, "msg": m} for c, m in v] for k, v in results.items()}, indent=1))
        return 0
    lines = [f"{r}: {m}" for r, f in results.items() for _c, m in f]
    for l in lines[:a.max]:
        print(l)
    if len(lines) > a.max:
        print(f"… {len(lines) - a.max} more (use --json)")
    if not lines and files:
        print(f"prose_lint: {len(files)} file(s), no findings")
    return 0


if __name__ == "__main__":
    sys.exit(main())
