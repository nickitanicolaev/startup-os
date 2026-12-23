#!/usr/bin/env python3
"""tracker.py: the one interface to the task tracker. Skills, scripts and scheduled tasks call
only this, so changing the backend changes nothing else.

The backend is `tracker.backend` in .claude/os.config.json:
  inhouse          one file per task in tasks/ (see tasks.py)
  plane            the Plane REST API, called from here (see tracker_remote.py)
  linear, github   their MCP servers, called by the agent (see "Agent calls")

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
  confirm INTENT RESULT       hand in the result of an agent call: JSON, @file, or - for stdin
  pending                     agent calls that were never confirmed
  drop INTENT                 give one up

Agent calls. Only the agent can reach an MCP server, so with `linear` and `github` an operation
prints one line and exits 3:
  TRACKER: agent-call {"intent": "w-abc234", "tool": "save_issue", "arguments": {...}}
The agent calls that tool of the tracker's server with exactly these arguments, then runs
`confirm`. That prints the next agent-call, or the normal output of the operation. Nothing is done
until a line says `TRACKER: ok`. Open calls wait in .claude/state/tracker-intents/: `w-` for a write,
kept in git so that another chat can finish it, `r-` for a read, ignored by git.

Statuses: backlog, todo, in-progress, blocked, done, cancelled.
Output: `TRACKER: ok <ID> ...` for a write, one line per task for a read, or JSON with --json
(before or after the operation). Errors: `TRACKER: error <why>` on stderr, exit 2.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import datetime as dt
import inspect
import json
import os
import re
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402
import tasks  # noqa: E402
import tracker_remote  # noqa: E402
from tracker_remote import TrackerError  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
VIEW = "wiki/states/active-tasks.md"
PRIORITY_RANK = {p: i for i, p in enumerate(tasks.PRIORITIES)}
INTENTS = ".claude/state/tracker-intents"
READS = ("get", "list", "find", "list-due", "view")


def one_line(s):
    return re.sub(r"\s+", " ", s or "").strip()


class InHouse:
    """Tasks as files in tasks/."""

    def __init__(self, repo, cfg):
        self.repo = Path(repo)
        self.prefixes = cfg["tracker"]["prefixes"]
        self.today = os_config.today(cfg)

    # reads
    def all(self, closed=True):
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
        return self.link(tid, tracker_remote.repo_file(self.repo, path), "attached")


def backend(repo=None):
    repo = repo or REPO
    cfg, error = os_config.load(repo)
    if error:
        raise TrackerError(f"config: {error}")
    name = cfg["tracker"]["backend"]
    return InHouse(repo, cfg) if name == "inhouse" else tracker_remote.REMOTE[name](repo, cfg)


# ---------- output ----------

def public(t):
    where = {"path": f"tasks/{t['path'].name}"} if "path" in t else {"url": t["url"]}
    return {**{k: t[k] for k in tasks.FIELDS}, **where, "body": t["body"]}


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
        where = f"../../tasks/{t['id']}.md" if "path" in t else t["url"]
        cells = [f"[{t['id']}]({where})" if where else t["id"], t["title"], t["prefix"], f"{t['status']} ({t['priority']})",
                 t["created"] or "unknown", t["owner"] or "not yet named", words.strip()]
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
    p = op("confirm")
    p.add_argument("intent")
    p.add_argument("result", help="JSON, @file, or - for stdin")
    op("pending")
    p = op("drop")
    p.add_argument("intent")
    return ap


# ---------- agent calls ----------

def intent_path(repo, name):
    if not re.fullmatch(r"[rw]-[a-z2-7]{6}", name):
        raise TrackerError(f"{name} is not an intent ID")
    return Path(repo) / INTENTS / f"{name}.json"


def load_intent(repo, name):
    p = intent_path(repo, name)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise TrackerError(f"no open intent {name}")
    except ValueError:
        raise TrackerError(f"intent {name} is unreadable: check the tracker, then drop it")


def intents(repo):
    """Every readable open intent, oldest first."""
    out = []
    for p in (Path(repo) / INTENTS).glob("[rw]-*.json"):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda i: (i["created"], i["intent"]))


def save_intent(repo, it):
    tasks.write(intent_path(repo, it["intent"]), json.dumps(it, indent=1, ensure_ascii=False) + "\n")


def call_line(it):
    return "TRACKER: agent-call " + json.dumps({"intent": it["intent"], **it["call"]}, ensure_ascii=False)


def new_intent(repo, argv, op, call):
    """The same write asked for twice is one intent, so it is not made twice."""
    kind = "r" if op in READS else "w"
    if kind == "w":
        for it in intents(repo):
            if it["argv"] == argv:
                return it
    name = f"{kind}-" + "".join(secrets.choice(tasks.BASE32) for _ in range(6))
    it = {"intent": name, "created": os_config.today(os_config.load(repo)[0]).isoformat(), "argv": argv,
          "results": [], "call": call}
    save_intent(repo, it)
    return it


def read_result(arg):
    if arg == "-":
        text = sys.stdin.read()
    elif arg.startswith("@"):
        text = Path(arg[1:]).read_text(encoding="utf-8")
    else:
        text = arg
    try:
        return json.loads(text)
    except ValueError:
        raise TrackerError("the result is not JSON")


def advance(b, a, results):
    """Run an operation with the results so far. (exit code, None), or (None, the next call)."""
    steps = perform(b, a)
    try:
        call = next(steps)
        for r in results:
            call = steps.send(r)
    except StopIteration as end:
        return end.value, None
    return None, {"tool": call[0], "arguments": call[1]}


def confirm(repo, b, name, result):
    it = load_intent(repo, name)
    results = it["results"] + [result]
    code, call = advance(b, parser().parse_args(it["argv"]), results)
    if call:
        it.update(results=results, call=call)
        save_intent(repo, it)
        print(call_line(it))
        return 3
    intent_path(repo, name).unlink()
    return code


# ---------- operations ----------

def perform(b, a):
    """One operation, as a generator. With `linear` and `github` it yields each call for the agent;
    the other backends never yield. Output comes last, after every call has its result."""
    as_json = getattr(a, "json", False)

    def ask(x):
        return (yield from x) if inspect.isgenerator(x) else x

    def dump(x):
        print(json.dumps(x, indent=1, ensure_ascii=False))

    def show(ts):
        if as_json:
            dump([public(t) for t in ts])
        else:
            print("\n".join(row(t) for t in ts) or "no tasks")

    def wrote(t, what):
        if as_json:
            dump(public(t))
        else:
            print(f"TRACKER: ok {t['id']} {what}")

    def note_skipped():
        if getattr(b, "skipped", 0):
            print(f"TRACKER: note {b.skipped} item(s) without an [ID] in the title are not shown", file=sys.stderr)

    if a.op == "create":
        old = (yield from ask(b.find(a.key))) if a.key else None
        if old:
            wrote(old, f"exists for {a.key}")
            return 0
        links = list(dict.fromkeys(([a.key] if a.key else []) + a.link))
        t = yield from ask(b.create(a.prefix, one_line(a.title), a.description, a.status, one_line(a.owner), a.due,
                                    a.priority, links))
        wrote(t, "created")
    elif a.op == "get":
        t = yield from ask(b.get(a.id))
        if as_json:
            dump(public(t))
        else:
            print(tasks.render(t, t["body"]) + (f"\n{t['url']}\n" if t.get("url") else ""), end="")
    elif a.op == "list":
        want = [s for s in a.status.split(",") if s]
        unknown = [s for s in want if s not in tasks.STATUSES]
        if unknown:
            raise TrackerError(f"unknown status {', '.join(unknown)}")
        every = yield from ask(b.all(closed=a.all or bool(set(want) & set(tasks.CLOSED))))
        show(order(t for t in every if (t["status"] in want if want else a.all or t["status"] not in tasks.CLOSED)
                   and (not a.prefix or t["prefix"] == a.prefix)))
        note_skipped()
    elif a.op == "find":
        t = yield from ask(b.find(a.key))
        if not t:
            print(f"TRACKER: none for {a.key}", file=sys.stderr)
            return 1
        wrote(t, f"[{t['status']}] {t['title']}")
    elif a.op == "list-due":
        limit = (os_config.today(os_config.load(REPO)[0]) + dt.timedelta(days=a.within)).isoformat()
        every = yield from ask(b.all(closed=False))
        show(sorted((t for t in every if t["due"] and t["due"] <= limit and t["status"] not in tasks.CLOSED),
                    key=lambda t: (t["due"], PRIORITY_RANK[t["priority"]])))
        note_skipped()
    elif a.op == "update-status":
        wrote((yield from ask(b.update_status(a.id, a.status, one_line(a.note)))), a.status)
    elif a.op == "set-due":
        wrote((yield from ask(b.set_due(a.id, a.due))), f"due {a.due or 'none'}")
    elif a.op == "link-doc":
        wrote((yield from ask(b.link(a.id, a.link))), f"linked {a.link}")
    elif a.op == "attach":
        wrote((yield from ask(b.attach(a.id, a.path))), f"attached {a.path}")
    elif a.op == "cancel":
        yield from ask(b.update_status(a.id, "cancelled", one_line(a.reason)))
        t = yield from ask(b.get(a.id))
        if t["status"] != "cancelled":
            print(f"TRACKER: error {a.id} reads back as {t['status']}", file=sys.stderr)
            return 1
        wrote(t, "cancelled (read back)")
    elif a.op == "view":
        every = yield from ask(b.all(closed=False))
        rows = view_rows(t for t in every if t["status"] not in tasks.CLOSED)
        if a.write:
            write_view(REPO, rows)
            print(f"TRACKER: ok {VIEW} ({len(rows)} open)")
        else:
            print("\n".join(rows) or "no open tasks")
        note_skipped()
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    a = parser().parse_args(argv)
    try:
        if a.op == "pending":
            print("\n".join(f"{it['created']} {' '.join(it['argv'])[:120]}\n{call_line(it)}" for it in intents(REPO))
                  or "no open agent calls")
            return 0
        if a.op == "drop":
            load_intent(REPO, a.intent)
            intent_path(REPO, a.intent).unlink()
            print(f"TRACKER: dropped {a.intent}")
            return 0
        b = backend()
        if a.op == "confirm":
            return confirm(REPO, b, a.intent, read_result(a.result))
        code, call = advance(b, a, [])
        if call:
            print(call_line(new_intent(REPO, argv, a.op, call)))
            return 3
        return code
    except (TrackerError, tasks.TaskError, OSError, KeyError, AttributeError, TypeError) as e:
        why = e if isinstance(e, (TrackerError, tasks.TaskError, OSError)) else f"unexpected answer from the tracker ({type(e).__name__}: {e})"
        print(f"TRACKER: error {why}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
