#!/usr/bin/env python3
"""register_pointer.py: the mechanical half of /register: pointer page + index entry + log entry.

Usage:
  python3 .claude/state/scripts/register_pointer.py <work/...md> --title "<Artifact title>" \
      --intent "<one sentence: what the doc is for, no conclusions>" [--kind "<artifact type>"] \
      [--tags a,b] [--no-task] [--dry-run]

The agent supplies only judgment (title, intent); this script writes:
  wiki/pointers/<slug>-status.md   in-progress pointer (descriptive + link, NO substantive claims)
  wiki/index.md                    one ≤25-word bullet under the pointers block for the domain
  wiki/log.md                      newest-first `register` entry
  task_id                          the doc's task, via tracker.py create --key doc:<slug> (skip with
                                   --no-task; failure is non-fatal and never fabricates an id)
Idempotent: an existing pointer is reported and nothing is written. Refuses pointer-exempt trees
(work/research/**) and paths outside work/. Exit 0 on success or "exists", 2 on refusal.
Slug = filename without .md and without a leading YYYY-MM-DD- date.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
EXEMPT = ("work/research/",)
# work/<domain>/ -> task prefix
DOMAIN_PREFIX = {"product": "PM", "brand": "BRAND", "finance": "FIN", "legal": "LEG", "marketing": "MKT",
                 "operations": "OPS", "relations": "REL", "sales": "SALES", "analysis": "PM"}


def today():
    return os_config.today(os_config.load(REPO)[0]).isoformat()


def slug_for(path):
    stem = Path(path).stem
    return re.sub(r"^\d{4}-\d{2}-\d{2}-", "", stem)


def clip_words(text, n):
    w = text.split()
    return " ".join(w[:n]) + ("…" if len(w) > n else "")


def yaml_quote(s):
    """Double-quoted YAML scalar: a title like 'Sprint 2: pilot' must not break the frontmatter."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def pointer_text(rel, title, intent, kind, tags, day, task_id):
    domain = rel.split("/")[1]
    tag_list = ", ".join(["pointer", domain] + [t for t in tags if t])
    task = f"task_id: {task_id}\n" if task_id else ""
    return (f"---\ntitle: {yaml_quote(title + ' — status')}\ntype: pointer\ncreated: {day}\nartifact_path: {rel}\n"
            f"artifact_status: in-progress\nregistered: {day}\n{task}sources_raw: []\n"
            f"sources_wiki: []\ntags: [{tag_list}]\n---\n\n# {title} — status\n\n## TL;DR\n\n"
            f"A {kind} is in progress at [`{rel}`](../../{rel}). Intent: {intent} Not yet validated: "
            f"treat its claims as work in progress.\n\n## Artifact\n\n- **Location**: [`{rel}`](../../{rel})\n"
            f"- **Status**: in-progress (registered {day})\n- **Intent**: {intent}\n\n## Connections\n\n"
            f"- (links only; conclusions enter at /validate)\n")


def add_index_entry(index_text, domain, bullet):
    lines = index_text.split("\n")
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("## Synthesis"))
    except StopIteration:
        start = 0
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    rx = re.compile(rf"^### {re.escape(domain)}\b", re.I)
    head = next((i for i in range(start, end) if rx.match(lines[i])), None)
    if head is None:
        insert = [f"### {domain.capitalize()} (1)", "", bullet, ""]
        lines[end:end] = insert
        return "\n".join(lines)
    m = re.search(r"\((\d+)\)\s*$", lines[head])
    if m:
        lines[head] = lines[head][:m.start(1)] + str(int(m.group(1)) + 1) + lines[head][m.end(1):]
    sub_end = next((i for i in range(head + 1, end) if lines[i].startswith("#")), end)
    # A new pointer is in progress, so it never goes into the section's Retired list
    # ("**Retired (N)**:" or "- **Retired (N)**"): insert after the last active bullet above it.
    retired = next((i for i in range(head + 1, sub_end)
                    if re.match(r"^(- )?\*\*Retired", lines[i])), sub_end)
    last = max((i for i in range(head + 1, retired) if lines[i].startswith("- ")), default=head + 1)
    lines.insert(last + 1, bullet)
    if last + 2 < len(lines) and lines[last + 2].startswith("#"):
        lines.insert(last + 2, "")
    return "\n".join(lines)


def add_log_entry(log_text, entry):
    i = log_text.find("\n## [")
    if i == -1:
        return log_text.rstrip("\n") + "\n\n" + entry
    return log_text[:i + 1] + entry + "\n" + log_text[i + 1:]


def register_task(slug, rel, title, intent):
    """(task id, None) or (None, why). Goes through tracker.py, so every backend works."""
    prefix = DOMAIN_PREFIX.get(rel.split("/")[1], "OPS")
    prefixes = os_config.load(REPO)[0]["tracker"]["prefixes"]
    prefix = prefix if prefix in prefixes else prefixes[0]
    try:
        p = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "tracker.py"), "create",
                            "--prefix", prefix, "--title", title, "--description", intent, "--status", "in-progress",
                            "--key", f"doc:{slug}", "--link", rel], capture_output=True, text=True, timeout=90,
                           env={**os.environ, "OS_REPO": str(REPO)})
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    m = re.search(r"^TRACKER: ok (\S+)", p.stdout, re.M)
    if m:
        return m.group(1), None
    if p.returncode == 3:  # linear and github: the agent makes the call, then writes the ID into the pointer
        return None, p.stdout.strip()
    lines = (p.stdout + p.stderr).strip().splitlines()
    return None, lines[-1][:160] if lines else "no TRACKER line"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path")
    ap.add_argument("--title", required=True)
    ap.add_argument("--intent", required=True)
    ap.add_argument("--kind", default="deliverable")
    ap.add_argument("--tags", default="")
    ap.add_argument("--no-task", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    p = Path(a.path)
    try:
        rel = p.resolve().relative_to(REPO.resolve()).as_posix() if p.is_absolute() else p.as_posix()
    except ValueError:
        rel = p.as_posix()
    if not rel.startswith("work/") or rel.count("/") < 2 or not rel.endswith(".md"):
        print(f"register_pointer: refused: {rel} is not a work/<domain>/... .md file")
        return 2
    if rel.startswith(EXEMPT):
        print(f"register_pointer: refused: {rel} is pointer-exempt (wiki/AGENTS.md §7)")
        return 2
    if not (REPO / rel).exists():
        print(f"register_pointer: refused: {rel} does not exist")
        return 2
    slug = slug_for(rel)
    ptr = REPO / "wiki/pointers" / f"{slug}-status.md"
    if ptr.exists():
        print(f"register_pointer: exists: wiki/pointers/{slug}-status.md (nothing written)")
        return 0
    intent = a.intent.strip().rstrip(".") + "."
    day = today()
    task_id, note = (None, "skipped (--no-task)") if (a.no_task or a.dry_run) else register_task(slug, rel, a.title, intent)
    tags = [t.strip() for t in a.tags.split(",")]
    text = pointer_text(rel, a.title, intent, a.kind, tags, day, task_id)
    domain = rel.split("/")[1]
    bullet = f"- [{a.title} — status](pointers/{slug}-status.md) — in progress: {clip_words(intent, 14)}"
    entry = f"## [{day}] register | {rel} → pointer wiki/pointers/{slug}-status.md (in-progress)\n\n- Intent: {clip_words(intent, 30)}\n"
    if a.dry_run:
        print(text)
        print(bullet)
        print(entry)
        return 0
    ptr.parent.mkdir(parents=True, exist_ok=True)
    ptr.write_text(text, encoding="utf-8")
    idx = REPO / "wiki/index.md"
    if idx.exists():
        idx.write_text(add_index_entry(idx.read_text(encoding="utf-8"), domain, bullet), encoding="utf-8")
    log = REPO / "wiki/log.md"
    if log.exists():
        log.write_text(add_log_entry(log.read_text(encoding="utf-8"), entry), encoding="utf-8")
    task_msg = f"task {task_id}" if task_id else f"task pending ({note})"
    print(f"register_pointer: wrote wiki/pointers/{slug}-status.md + index + log; {task_msg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
