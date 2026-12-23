#!/usr/bin/env python3
"""tasks.py: the in-house task files behind tracker.py (backend `inhouse`).

One task is one file, tasks/<ID>.md:
    ---
    id: PM-004
    title: "Call the first five customers"
    status: todo                 backlog | todo | in-progress | blocked | done | cancelled
    owner: "Ada"
    due: 2030-01-31              empty when there is none
    priority: medium             urgent | high | medium | low | none
    prefix: PM
    links: ["doc:customer-calls", "work/sales/reference/customer-calls.md"]
    created: 2030-01-02
    updated: 2030-01-03
    ---
    <description>

    ## Log
    - 2030-01-02: created (todo)

IDs. Two chats that work at the same time cannot agree on the next number, so a new task gets a
temporary ID, <PREFIX>-new-<6 base32 characters>. After /goodbye folds the chats together,
`assign` gives each one the next <PREFIX>-<NNN>, renames its file and replaces the temporary ID
everywhere in the repo (raw/ excepted, it is never rewritten). A cancelled task keeps its file,
so a number is never used twice.

Usage:
  tasks.py assign [--dry-run]   give final IDs to every temporary one
  tasks.py check [--final]      exit 1 on a duplicate ID or a malformed file; with --final (CI on
                                main) also on a temporary ID left anywhere in the repo
Read and change tasks through tracker.py, never through this file's functions.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
FIELDS = ("id", "title", "status", "owner", "due", "priority", "prefix", "links", "created", "updated")
STATUSES = ("backlog", "todo", "in-progress", "blocked", "done", "cancelled")
CLOSED = ("done", "cancelled")
PRIORITIES = ("urgent", "high", "medium", "low", "none")
BASE32 = "abcdefghijklmnopqrstuvwxyz234567"
FINAL_ID = re.compile(r"([A-Z]{2,8})-(\d{3,})")
TEMP_ID = re.compile(r"([A-Z]{2,8})-new-([a-z2-7]{6})")
TEMP_ANYWHERE = re.compile(r"(?<![A-Za-z0-9-])[A-Z]{2,8}-new-[a-z2-7]{6}(?![A-Za-z0-9])")
MAX_TEXT_BYTES = 5_000_000


class TaskError(Exception):
    pass


def is_date(s):
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or "")) and bool(dt.date.fromisoformat(s))
    except ValueError:
        return False


def folder(repo):
    return Path(repo) / "tasks"


def files(repo):
    return sorted(p for p in folder(repo).glob("*.md") if p.name != "README.md")


def parse(text):
    """(fields, body). Raises TaskError on anything that is not a task file."""
    m = re.match(r"---\n(.*?)\n---\n?(.*)\Z", text.replace("\r\n", "\n"), re.S)
    if not m:
        raise TaskError("no frontmatter")
    t = {}
    for line in m.group(1).split("\n"):
        k, sep, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if not sep or not k:
            raise TaskError(f"unreadable frontmatter line: {line[:60]}")
        if v[:1] in ('"', "["):
            try:
                v = json.loads(v)
            except ValueError:
                raise TaskError(f"unreadable value for {k}")
        t[k] = v
    t.setdefault("links", [])
    if t["links"] == "":
        t["links"] = []
    return t, m.group(2).strip("\n")


def render(t, body):
    lines = ["---"]
    for k in FIELDS:
        v = t.get(k) or ([] if k == "links" else "")
        lines.append(f"{k}: " + (json.dumps(v, ensure_ascii=False) if k in ("title", "owner", "links") else str(v)))
    return "\n".join(lines).replace(": \n", ":\n") + "\n---\n\n" + body.strip("\n") + "\n"


def field_problems(t):
    bad = [f"missing {k}" for k in FIELDS if k not in t]
    if bad:
        return bad
    if not (FINAL_ID.fullmatch(t["id"]) or TEMP_ID.fullmatch(t["id"])):
        bad.append(f"bad id {t['id']!r}")
    elif t["id"].split("-")[0] != t["prefix"]:
        bad.append(f"prefix {t['prefix']!r} does not match the id")
    if not str(t["title"]).strip():
        bad.append("empty title")
    if t["status"] not in STATUSES:
        bad.append(f"bad status {t['status']!r}")
    if t["priority"] not in PRIORITIES:
        bad.append(f"bad priority {t['priority']!r}")
    for k in ("created", "updated"):
        if not is_date(t[k]):
            bad.append(f"bad {k} date {t[k]!r}")
    if t["due"] and not is_date(t["due"]):
        bad.append(f"bad due date {t['due']!r}")
    if not isinstance(t["links"], list) or not all(isinstance(x, str) for x in t["links"]):
        bad.append("links is not a list of strings")
    return bad


def load_all(repo):
    """Every readable task as a dict with `path` and `body`, sorted by ID."""
    out = []
    for p in files(repo):
        try:
            t, body = parse(p.read_text(encoding="utf-8"))
        except (TaskError, UnicodeDecodeError):
            continue
        if not field_problems(t):
            out.append({**t, "path": p, "body": body})
    return sorted(out, key=lambda t: sort_key(t["id"]))


def sort_key(task_id):
    m = FINAL_ID.fullmatch(task_id)
    return (task_id.split("-")[0], 0, int(m.group(2)), "") if m else (task_id.split("-")[0], 1, 0, task_id)


def problems(repo, final=False):
    """Duplicate IDs, malformed files, and with final=True any temporary ID left in the repo."""
    bad, seen = [], {}
    for p in files(repo):
        try:
            t, _ = parse(p.read_text(encoding="utf-8"))
        except (TaskError, UnicodeDecodeError) as e:
            bad.append(f"tasks/{p.name}: {e}")
            continue
        bad += [f"tasks/{p.name}: {x}" for x in field_problems(t)]
        tid = str(t.get("id", ""))
        # PM-4 and PM-004 are the same number, so compare the number and not the text.
        m = re.fullmatch(r"([A-Za-z]+)-(\d+)", tid)
        key = (m.group(1).upper(), int(m.group(2))) if m else tid.lower()
        if key in seen:
            bad.append(f"duplicate task ID {tid}: tasks/{seen[key]} and tasks/{p.name}")
        seen.setdefault(key, p.name)
        if tid and p.stem != tid:
            bad.append(f"tasks/{p.name}: file name does not match id {tid}")
    if final:
        for p in text_files(repo):
            hit = TEMP_ANYWHERE.search(p.name) or TEMP_ANYWHERE.search(read_text(p) or "")
            if hit:
                bad.append(f"temporary ID {hit.group(0)} left in {p.relative_to(repo).as_posix()} (run tasks.py assign)")
    return bad


def read_text(p):
    try:
        if p.is_symlink() or p.stat().st_size > MAX_TEXT_BYTES:
            return None
        return p.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def text_files(repo):
    """Tracked and new files, without ignored ones and without raw/ (immutable)."""
    p = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                       capture_output=True)
    if p.returncode:
        raise TaskError("git ls-files failed: " + p.stderr.decode("utf-8", "replace").strip())
    names = sorted(set(p.stdout.decode("utf-8", "surrogateescape").split("\0")) - {""})
    return [Path(repo) / n for n in names if not n.startswith("raw/") and (Path(repo) / n).is_file()]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def new_id(repo, prefix):
    while True:
        tid = f"{prefix}-new-" + "".join(secrets.choice(BASE32) for _ in range(6))
        if not (folder(repo) / f"{tid}.md").exists():
            return tid


def with_log(body, line):
    """Append a line to the task's ## Log, which is always its last section."""
    if not re.search(r"^## Log\s*$", body, re.M):
        body = body.rstrip("\n") + "\n\n## Log\n"
    return body.rstrip("\n") + ("\n\n" if body.rstrip().endswith("## Log") else "\n") + line


def assign(repo, dry_run=False):
    """Give every temporary ID its final number. Returns [(temporary, final)], oldest first."""
    bad = problems(repo)
    if bad:
        raise TaskError("fix these first: " + "; ".join(bad))
    every = load_all(repo)
    top = {}
    for t in every:
        m = FINAL_ID.fullmatch(t["id"])
        if m:
            top[m.group(1)] = max(top.get(m.group(1), 0), int(m.group(2)))
    mapping = []
    for t in sorted((t for t in every if TEMP_ID.fullmatch(t["id"])), key=lambda t: (t["created"], t["id"])):
        top[t["prefix"]] = top.get(t["prefix"], 0) + 1
        mapping.append((t["id"], f"{t['prefix']}-{top[t['prefix']]:03d}"))
    if not mapping or dry_run:
        return mapping
    final = dict(mapping)
    for p in text_files(repo):
        text = read_text(p)
        if text and "-new-" in text:
            new = TEMP_ANYWHERE.sub(lambda m: final.get(m.group(0), m.group(0)), text)
            if new != text:
                p.write_bytes(new.encode("utf-8"))
    for old, new in mapping:
        os.rename(folder(repo) / f"{old}.md", folder(repo) / f"{new}.md")
    return mapping


def main(argv=None):
    ap = argparse.ArgumentParser(description="In-house task files: final IDs and checks")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("assign", help="give final IDs to every temporary one")
    a.add_argument("--dry-run", action="store_true")
    c = sub.add_parser("check", help="exit 1 on duplicate IDs or malformed files")
    c.add_argument("--final", action="store_true", help="also fail on a temporary ID left in the repo")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "assign":
            mapping = assign(REPO, args.dry_run)
            for old, new in mapping:
                print(f"{old} -> {new}")
            print(f"tasks: {len(mapping)} ID(s) {'to assign' if args.dry_run else 'assigned'}")
            return 0
        bad = problems(REPO, args.final)
    except TaskError as e:
        print(f"tasks: {e}", file=sys.stderr)
        return 1
    for b in bad:
        print(f"tasks: {b}")
    print(f"tasks: {len(files(REPO))} file(s), {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
