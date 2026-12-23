#!/usr/bin/env python3
"""tracker.py: the one interface to the task tracker. Skills, scripts and scheduled tasks call
only this, so changing the backend changes nothing else.

The backend is `tracker.backend` in .claude/os.config.json. This version ships `inhouse`: one
file per task in tasks/ (see tasks.py). `plane`, `linear` and `github` are reserved names; choosing
one here stops with an error instead of writing somewhere else.

  create --title T [--prefix PM] [--description D] [--status todo] [--owner O] [--due DATE]
         [--priority medium] [--key doc:<slug>] [--link L ...]
                              with --key, an existing task for that key is returned, not doubled
  get ID                      one task
  list [--status S,S] [--prefix P] [--all]     open tasks, or every task
  find --key doc:<slug>       the task that carries this key; exit 1 when there is none
  list-due --within DAYS      open tasks due by then, overdue ones first
  update-status ID STATUS [--note N]
  set-due ID DATE|none
  link-doc ID LINK            a key (doc:<slug>), a repo path or a URL
  attach ID PATH              a file that exists in this repo
  cancel ID [--reason R]      sets cancelled, reads it back, exits 1 when it did not stick
  view [--write]              the rows of wiki/states/active-tasks.md, derived from `list`

Statuses: backlog, todo, in-progress, blocked, done, cancelled.
Output: `TRACKER: ok <ID> ...` for a write, one line per task for a read, or JSON with --json
(before or after the operation). Errors: `TRACKER: error <why>` on stderr, exit 2.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402
import tasks  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
VIEW = "wiki/states/active-tasks.md"
PRIORITY_RANK = {p: i for i, p in enumerate(tasks.PRIORITIES)}


class TrackerError(Exception):
    pass


def one_line(s):
    return re.sub(r"\s+", " ", s or "").strip()


class InHouse:
    """Tasks as files in tasks/."""

    def __init__(self, repo, cfg):
        self.repo = Path(repo)
        self.prefixes = cfg["tracker"]["prefixes"]
        self.today = os_config.today(cfg)

    # reads
    def all(self):
        return tasks.load_all(self.repo)

    def get(self, tid):
        hits = [t for t in self.all() if t["id"] == tid]
        if len(hits) > 1:
            raise TrackerError(f"{tid} is used by {len(hits)} files (run tasks.py check)")
        if not hits:
            broken = (tasks.folder(self.repo) / f"{tid}.md").exists()
            raise TrackerError(f"{tid} is malformed (run tasks.py check)" if broken else f"no task {tid}")
        return hits[0]

    def find(self, key):
        hits = [t for t in self.all() if key in t["links"]]
        live = [t for t in hits if t["status"] != "cancelled"]
        return (live or hits or [None])[0]

    # writes
    def save(self, t, note=None):
        t["updated"] = self.today.isoformat()
        body = tasks.with_log(t["body"], f"- {t['updated']}: {note}") if note else t["body"]
        bad = tasks.field_problems(t)
        if bad:
            raise TrackerError("; ".join(bad))
        tasks.write(tasks.folder(self.repo) / f"{t['id']}.md", tasks.render(t, body))
        return self.get(t["id"])

    def create(self, prefix, title, description, status, owner, due, priority, links):
        if prefix not in self.prefixes:
            raise TrackerError(f"prefix {prefix} is not in tracker.prefixes ({', '.join(self.prefixes)})")
        day = self.today.isoformat()
        t = {"id": tasks.new_id(self.repo, prefix), "title": one_line(title), "status": status,
             "owner": one_line(owner), "due": due, "priority": priority, "prefix": prefix,
             "links": links, "created": day, "body": (description or "").strip()}
        return self.save(t, f"created ({status})")

    def update_status(self, tid, status, note=None):
        t = self.get(tid)
        old, t["status"] = t["status"], status
        return self.save(t, f"{old} -> {status}" + (f": {one_line(note)}" if note else ""))

    def set_due(self, tid, due):
        t = self.get(tid)
        old, t["due"] = t["due"], due
        return self.save(t, f"due {old or 'none'} -> {due or 'none'}")

    def link(self, tid, link, verb="linked"):
        t = self.get(tid)
        if link in t["links"]:
            return t
        t["links"] = t["links"] + [link]
        return self.save(t, f"{verb} {link}")

    def attach(self, tid, path):
        p = (self.repo / path).resolve()
        try:
            rel = p.relative_to(self.repo.resolve()).as_posix()
        except ValueError:
            raise TrackerError(f"{path} is outside this repo")
        if not p.is_file():
            raise TrackerError(f"{path} does not exist")
        return self.link(tid, rel, "attached")


def backend(repo=None):
    repo = repo or REPO
    cfg, error = os_config.load(repo)
    if error:
        raise TrackerError(f"config: {error}")
    name = cfg["tracker"]["backend"]
    if name != "inhouse":
        raise TrackerError(f"backend '{name}' is not available in this version; set tracker.backend to inhouse")
    return InHouse(repo, cfg)


# ---------- output ----------

def public(t):
    return {**{k: t[k] for k in tasks.FIELDS}, "path": f"tasks/{t['path'].name}", "body": t["body"]}


def row(t):
    bits = [t["id"], f"[{t['status']}]", t["title"], f"due {t['due'] or 'none'}", t["priority"], t["owner"] or "no owner"]
    return " | ".join(bits)


def order(ts):
    return sorted(ts, key=lambda t: (PRIORITY_RANK[t["priority"]], t["due"] or "9999", tasks.sort_key(t["id"])))


def cell(s):
    return one_line(s).replace("|", "\\|")


def summary(t, limit=40):
    """First paragraph of the description, at most 40 words."""
    text = re.split(r"^## Log\s*$", t["body"], flags=re.M)[0].strip()
    w = one_line(re.split(r"\n\s*\n", text)[0]).split()
    return " ".join(w[:limit]) + ("…" if len(w) > limit else "")


def view_rows(ts):
    out = []
    for t in order(ts):
        words = summary(t) + (f" Due {t['due']}." if t["due"] else "")
        cells = [f"[{t['id']}](../../tasks/{t['id']}.md)", t["title"], t["prefix"], f"{t['status']} ({t['priority']})",
                 t["created"], t["owner"] or "not yet named", words.strip()]
        out.append("| " + " | ".join([cells[0]] + [cell(c) for c in cells[1:]]) + " |")
    return out


def write_view(repo, rows):
    """Replace the rows under `### Active` and the refresh date. The rest of the page stays."""
    p = Path(repo) / VIEW
    lines = p.read_text(encoding="utf-8").split("\n")
    head = next((i for i, l in enumerate(lines) if l.startswith("### Active")), None)
    sep = next((i for i in range(head or 0, len(lines)) if re.match(r"^\|[\s:|-]+\|$", lines[i])), None)
    if head is None or sep is None:
        raise TrackerError(f"{VIEW} has no table under '### Active'")
    end = sep + 1
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    lines[sep + 1:end] = rows
    day = os_config.today(os_config.load(repo)[0]).isoformat()
    text = re.sub(r"^last_refresh:.*$", f"last_refresh: {day}", "\n".join(lines), count=1, flags=re.M)
    tasks.write(p, text)


def date_arg(s):
    if s.lower() in ("", "none"):
        return ""
    if not tasks.is_date(s):
        raise argparse.ArgumentTypeError(f"{s!r} is not YYYY-MM-DD or none")
    return s


def parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    ap = argparse.ArgumentParser(description="One interface to the task tracker", parents=[common])
    sub = ap.add_subparsers(dest="op", required=True)

    def op(name, **kw):
        return sub.add_parser(name, parents=[common], **kw)
    p = op("create")
    p.add_argument("--title", required=True)
    p.add_argument("--prefix", default="PM")
    p.add_argument("--description", default="")
    p.add_argument("--status", choices=tasks.STATUSES, default="todo")
    p.add_argument("--owner", default="")
    p.add_argument("--due", type=date_arg, default="")
    p.add_argument("--priority", choices=tasks.PRIORITIES, default="medium")
    p.add_argument("--key", help="idempotency key, doc:<slug>")
    p.add_argument("--link", action="append", default=[])
    p = op("get")
    p.add_argument("id")
    p = op("list")
    p.add_argument("--status", default="")
    p.add_argument("--prefix", default="")
    p.add_argument("--all", action="store_true", help="closed tasks too")
    p = op("find")
    p.add_argument("--key", required=True)
    p = op("list-due")
    p.add_argument("--within", type=int, required=True, metavar="DAYS")
    p = op("update-status")
    p.add_argument("id")
    p.add_argument("status", choices=tasks.STATUSES)
    p.add_argument("--note")
    p = op("set-due")
    p.add_argument("id")
    p.add_argument("due", type=date_arg)
    p = op("link-doc")
    p.add_argument("id")
    p.add_argument("link")
    p = op("attach")
    p.add_argument("id")
    p.add_argument("path")
    p = op("cancel")
    p.add_argument("id")
    p.add_argument("--reason")
    p = op("view")
    p.add_argument("--write", action="store_true")
    return ap


def main(argv=None):
    a = parser().parse_args(argv)
    as_json = getattr(a, "json", False)

    def show(ts):
        print(json.dumps([public(t) for t in ts], indent=1, ensure_ascii=False) if as_json
              else "\n".join(row(t) for t in ts) or "no tasks")

    def wrote(t, what):
        print(json.dumps(public(t), indent=1, ensure_ascii=False) if as_json else f"TRACKER: ok {t['id']} {what}")

    try:
        b = backend()
        if a.op == "create":
            old = b.find(a.key) if a.key else None
            if old:
                wrote(old, f"exists for {a.key}")
                return 0
            links = list(dict.fromkeys(([a.key] if a.key else []) + a.link))
            wrote(b.create(a.prefix, a.title, a.description, a.status, a.owner, a.due, a.priority, links), "created")
        elif a.op == "get":
            t = b.get(a.id)
            print(json.dumps(public(t), indent=1, ensure_ascii=False) if as_json else tasks.render(t, t["body"]), end="")
            if as_json:
                print()
        elif a.op == "list":
            want = [s for s in a.status.split(",") if s]
            unknown = [s for s in want if s not in tasks.STATUSES]
            if unknown:
                raise TrackerError(f"unknown status {', '.join(unknown)}")
            show(order(t for t in b.all() if (t["status"] in want if want else a.all or t["status"] not in tasks.CLOSED)
                       and (not a.prefix or t["prefix"] == a.prefix)))
        elif a.op == "find":
            t = b.find(a.key)
            if not t:
                print(f"TRACKER: none for {a.key}", file=sys.stderr)
                return 1
            wrote(t, f"[{t['status']}] {t['title']}")
        elif a.op == "list-due":
            limit = (b.today + dt.timedelta(days=a.within)).isoformat()
            show(sorted((t for t in b.all() if t["due"] and t["due"] <= limit and t["status"] not in tasks.CLOSED),
                        key=lambda t: (t["due"], PRIORITY_RANK[t["priority"]])))
        elif a.op == "update-status":
            wrote(b.update_status(a.id, a.status, a.note), a.status)
        elif a.op == "set-due":
            wrote(b.set_due(a.id, a.due), f"due {a.due or 'none'}")
        elif a.op == "link-doc":
            wrote(b.link(a.id, a.link), f"linked {a.link}")
        elif a.op == "attach":
            wrote(b.attach(a.id, a.path), f"attached {a.path}")
        elif a.op == "cancel":
            b.update_status(a.id, "cancelled", a.reason)
            t = b.get(a.id)
            if t["status"] != "cancelled":
                print(f"TRACKER: error {a.id} reads back as {t['status']}", file=sys.stderr)
                return 1
            wrote(t, "cancelled (read back)")
        elif a.op == "view":
            rows = view_rows(t for t in b.all() if t["status"] not in tasks.CLOSED)
            if a.write:
                write_view(REPO, rows)
                print(f"TRACKER: ok {VIEW} ({len(rows)} open)")
            else:
                print("\n".join(rows) or "no open tasks")
    except (TrackerError, tasks.TaskError, OSError) as e:
        print(f"TRACKER: error {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
