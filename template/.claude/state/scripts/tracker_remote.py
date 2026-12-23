#!/usr/bin/env python3
"""tracker_remote.py: the backends of tracker.py for an external tracker.

`plane`   talks to the Plane REST API itself, with curl (Plane's edge refuses Python's HTTP client).
          The key is PLANE_API_KEY, or a placeholder that the cloud environment's proxy replaces.
`linear`, `github`
          are reached through their MCP servers, which only the agent can call. Their methods are
          generators: each `yield (tool, arguments)` is one call the agent makes, and the value sent
          back is its result. tracker.py stores the open call as an intent and runs the generator
          again from the start on every `confirm`, so a method must do the same calls each time.

What a tracker has no field for sits in the first lines of the description:
    - Key: `doc:<slug>`      - Owner: Ada      - Prefix: PM      - Link: `work/sales/reference/icp.md`

IDs: Plane tasks are numbered here, `[PM-004] Title`. Linear keeps its own ID (`ACME-12`) and a
GitHub issue is `GH-<number>`, because those trackers number a task when it is created.

Status names: DEFAULT_STATUS below, changed per startup in `tracker.status_map`.
Use it through tracker.py. Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import html
import json
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tasks  # noqa: E402

PLANE_API = "https://api.plane.so/api/v1"
MAX_PAGES = 50
DEFAULT_STATUS = {
    "plane": {"backlog": "Backlog", "todo": "Todo", "in-progress": "In Progress", "blocked": "Blocked",
              "done": "Done", "cancelled": "Cancelled"},
    "linear": {"backlog": "Backlog", "todo": "Todo", "in-progress": "In Progress", "blocked": "Blocked",
               "done": "Done", "cancelled": "Canceled"},
    # Labels. An open issue without one is `todo`; a closed one without one is `done`.
    "github": {"backlog": "status:backlog", "todo": "", "in-progress": "status:in-progress",
               "blocked": "status:blocked", "done": "", "cancelled": "status:cancelled"},
}
# A state this map does not name is read by its group, so a renamed or extra state still counts.
GROUPS = {"triage": "backlog", "backlog": "backlog", "unstarted": "todo", "started": "in-progress",
          "completed": "done", "cancelled": "cancelled", "canceled": "cancelled", "duplicate": "cancelled"}
META = re.compile(r"^\s*(?:[-*]\s+)?(Key|Owner|Prefix|Link):\s+(.+?)\s*$")


class TrackerError(Exception):
    pass


# ---------- shared ----------

def status_names(name, cfg):
    return {**DEFAULT_STATUS[name], **cfg["tracker"]["status_map"]}


def read_status(names, state, group=""):
    """Our status for a tracker's state name. When two statuses share a name, the plainer one wins."""
    for s in ("todo", "in-progress", "done", "cancelled", "backlog", "blocked"):
        if names[s] and names[s].lower() == (state or "").strip().lower():
            return s
    known = GROUPS.get((group or "").lower()) or GROUPS.get((state or "").lower())
    if not known:
        raise TrackerError(f"state {state!r} is not in tracker.status_map")
    return known


def clean(v):
    """A stored value without the markup a tracker may have put around it."""
    m = re.fullmatch(r"\[([^\]]+)\]\([^)]*\)", v)
    return (m.group(1) if m else v).strip("`<>").strip()


def split_meta(text):
    """({'Key': [..], 'Owner': [..], ...}, the description without those first lines)."""
    meta, lines = {"Key": [], "Owner": [], "Prefix": [], "Link": []}, (text or "").replace("\r\n", "\n").strip().split("\n")
    n = 0
    for n, line in enumerate(lines + ["end"]):
        m = META.match(line)
        if m:
            meta[m.group(1)].append(clean(m.group(2)))
        elif line.strip() or not any(meta.values()):
            break
    return meta, "\n".join(lines[n:]).strip()


def meta_lines(key="", owner="", prefix="", links=()):
    out = [f"Key: `{key}`"] if key else []
    out += [f"Owner: {owner}"] if owner else []
    out += [f"Prefix: {prefix}"] if prefix else []
    return out + [f"Link: {x}" if "://" in x else f"Link: `{x}`" for x in links]


def as_markdown(lines, body):
    return "\n".join(f"- {x}" for x in lines) + ("\n\n" if lines and body else "") + body


def split_key(links):
    key = next((x for x in links if x.startswith("doc:")), "")
    return key, [x for x in links if x != key]


def repo_file(repo, path):
    """The path of an existing file inside this repo, relative to its root."""
    p = (Path(repo) / path).resolve()
    try:
        rel = p.relative_to(Path(repo).resolve()).as_posix()
    except ValueError:
        raise TrackerError(f"{path} is outside this repo")
    if not p.is_file():
        raise TrackerError(f"{path} does not exist")
    return rel


def check_new(cfg, prefix, title):
    if prefix not in cfg["tracker"]["prefixes"]:
        raise TrackerError(f"prefix {prefix} is not in tracker.prefixes ({', '.join(cfg['tracker']['prefixes'])})")
    if not title.strip():
        raise TrackerError("empty title")


def task(**kw):
    t = {k: [] if k == "links" else "" for k in tasks.FIELDS}
    return {**t, "url": "", "body": "", **kw}


def day(s):
    return s[:10] if isinstance(s, str) and tasks.is_date(s[:10]) else ""


# ---------- plane ----------

def to_text(markup):
    s = re.sub(r"<br\s*/?>|</(?:p|li|div|h\d|tr|pre|blockquote)>", "\n", markup or "")
    return html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").strip()


def to_html(text):
    parts = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    return "".join("<p>" + html.escape(p, quote=False).replace("\n", "<br/>") + "</p>" for p in parts)


class Plane:
    TITLE = re.compile(r"\[([A-Z]{2,8}-\d+)\]\s*(.*)", re.S)
    META_P = re.compile(r"\s*<p[^>]*>(?:Key|Owner|Prefix|Link): .*?</p>", re.S)

    def __init__(self, repo, cfg):
        p = cfg["tracker"]["plane"]
        self.repo, self.cfg = Path(repo), cfg
        api = (p.get("api") or PLANE_API).rstrip("/")
        self.base = f"{api}/workspaces/{p['workspace']}/projects/{p['project_id']}/"
        self.key = os.environ.get("PLANE_API_KEY") or "proxy-injected"
        self.names = status_names("plane", cfg)
        self.wait = float(os.environ.get("OS_TRACKER_BACKOFF") or 5)
        self.skipped = 0
        self._states = None

    # transport
    def curl(self, args, config=""):
        cmd = ["curl", "-q", "-sS", "--max-time", "30", "-w", "\n%{http_code}", "-K", "-", *args]
        try:
            p = subprocess.run(cmd, input=config, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            raise TrackerError(f"plane: curl failed ({type(e).__name__})")
        body, _, code = p.stdout.rpartition("\n")
        if p.returncode:
            raise TrackerError("plane: no connection (" + (p.stderr.strip().split("\n")[-1][:120] or "curl error") + ")")
        return int(code), body

    def call(self, method, path, data=None):
        header = f'header = "X-API-Key: {self.key}"\n'
        for attempt in range(4):
            with tempfile.TemporaryDirectory() as d:
                args = ["-X", method, self.base + path]
                if data is not None:
                    f = Path(d) / "body.json"
                    f.write_text(json.dumps(data), encoding="utf-8")
                    args += ["-H", "Content-Type: application/json", "--data-binary", f"@{f}"]
                code, body = self.curl(args, header)
            if code != 429 or attempt == 3:
                break
            time.sleep(self.wait * (attempt + 1))
        if code in (401, 403):
            raise TrackerError(f"plane: HTTP {code}, the key is missing or has no access (os/environment-guide.md)")
        if not 200 <= code < 300:
            raise TrackerError(f"plane: HTTP {code} on {method} {path.split('?')[0]}")
        try:
            return json.loads(body) if body.strip() else {}
        except ValueError:
            raise TrackerError(f"plane: {method} {path.split('?')[0]} did not answer with JSON")

    def pages(self, path):
        cursor, out = "", []
        for _ in range(MAX_PAGES):
            d = self.call("GET", f"{path}?per_page=100" + (f"&cursor={cursor}" if cursor else ""))
            if isinstance(d, list):
                return out + d
            out += d.get("results") or []
            if not d.get("next_page_results") or not d.get("next_cursor"):
                return out
            cursor = d["next_cursor"]
        raise TrackerError(f"plane: more than {MAX_PAGES} pages of {path}")

    # states
    def states(self):
        if self._states is None:
            self._states = {s["id"]: s for s in self.pages("states/")}
        return self._states

    def state_id(self, status):
        want = self.names[status]
        for sid, s in self.states().items():
            if s.get("name", "").strip().lower() == want.lower():
                return sid
        raise TrackerError(f"plane has no state {want!r} for {status}: add it, or set tracker.status_map")

    # reads
    def items(self):
        """Every work item as (task, raw item). Items without an [ID] in the title are counted, not returned."""
        out, self.skipped = [], 0
        for it in self.pages("work-items/"):
            t = self.convert(it)
            if t:
                out.append((t, it))
            else:
                self.skipped += 1
        return out

    def convert(self, it):
        m = self.TITLE.match(it.get("name") or "")
        if not m:
            return None
        meta, body = split_meta(to_text(it.get("description_html")) or it.get("description_stripped") or "")
        ext = it.get("external_id") or ""
        s = self.states().get(it.get("state")) or {}
        return task(id=m.group(1), title=m.group(2).strip(), status=read_status(self.names, s.get("name"), s.get("group")),
                    owner=(meta["Owner"] or [""])[0], due=day(it.get("target_date")), prefix=m.group(1).split("-")[0],
                    priority=it.get("priority") if it.get("priority") in tasks.PRIORITIES else "none",
                    links=([ext] if ext.startswith("doc:") else []) + meta["Link"],
                    created=day(it.get("created_at")), updated=day(it.get("updated_at")), body=body)

    def all(self, closed=True):
        return [t for t, _ in self.items()]

    def pair(self, tid):
        hits = [x for x in self.items() if x[0]["id"] == tid]
        if len(hits) != 1:
            raise TrackerError(f"{tid} is used by {len(hits)} work items in Plane" if hits else f"no task {tid}")
        return hits[0]

    def get(self, tid):
        return self.pair(tid)[0]

    def find(self, key):
        hits = [t for t in self.all() if key in t["links"]]
        return ([t for t in hits if t["status"] != "cancelled"] or hits or [None])[0]

    # writes
    def patch(self, item, data):
        self.call("PATCH", f"work-items/{item['id']}/", data)

    def comment(self, item, text):
        self.call("POST", f"work-items/{item['id']}/comments/", {"comment_html": to_html(text)})

    def number(self, items, prefix):
        used = [int(m) for t, it in items for s in (t["id"], it.get("external_id") or "")
                for m in re.findall(rf"^{prefix}-(\d+)$", s)]
        return f"{prefix}-{max(used, default=0) + 1:03d}"

    def create(self, prefix, title, description, status, owner, due, priority, links):
        check_new(self.cfg, prefix, title)
        key, links = split_key(links)
        state, tid = self.state_id(status), self.number(self.items(), prefix)
        data = {"name": f"[{tid}] {title}", "external_id": key or tid, "external_source": "startup-os", "state": state,
                "priority": priority, "target_date": due or None,
                "description_html": to_html("\n".join(meta_lines(owner=owner, links=links))) + to_html(description or "")
                or "<p></p>"}
        new = self.call("POST", "work-items/", data)
        if not new.get("id"):
            raise TrackerError("plane: the create call returned no id; look in Plane before you try again")
        # Two chats can take the same number at the same time. The older item keeps it.
        for _ in range(3):
            items = self.items()
            same = sorted((it.get("created_at") or "", it["id"]) for t, it in items if t["id"] == tid)
            if len(same) < 2 or same[0][1] == new["id"]:
                return self.get(tid) if len(same) == 1 else next(t for t, it in items if it["id"] == new["id"])
            tid = self.number(items, prefix)
            self.patch(new, {"name": f"[{tid}] {title}", "external_id": key or tid})
        raise TrackerError(f"{tid} is still used twice in Plane: change one by hand")

    def update_status(self, tid, status, note=None):
        t, it = self.pair(tid)
        self.patch(it, {"state": self.state_id(status)})
        if note:
            self.comment(it, f"{t['status']} -> {status}: {note}")
        return {**t, "status": status}

    def set_due(self, tid, due):
        t, it = self.pair(tid)
        self.patch(it, {"target_date": due or None})
        return {**t, "due": due}

    def link(self, tid, link):
        t, it = self.pair(tid)
        if link in t["links"]:
            return t
        if link.startswith("doc:") and not (it.get("external_id") or "").startswith("doc:"):
            self.patch(it, {"external_id": link})
        else:
            markup = it.get("description_html") or ""
            m = self.META_P.match(markup)
            lines = meta_lines(owner=t["owner"], links=[x for x in t["links"] if x != it.get("external_id")] + [link])
            self.patch(it, {"description_html": to_html("\n".join(lines)) + (markup[m.end():] if m else markup)})
        return {**t, "links": t["links"] + [link]}

    def attach(self, tid, path):
        """Upload a copy. A new copy of the same file replaces the old one, after the upload worked."""
        rel = repo_file(self.repo, path)
        f = self.repo / rel
        t, it = self.pair(tid)
        at = f"work-items/{it['id']}/attachments/"
        before = self.pages(at)
        kind = "text/markdown" if f.suffix == ".md" else mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        d = self.call("POST", at, {"name": f.name, "size": f.stat().st_size, "type": kind})
        up, asset = d.get("upload_data") or {}, d.get("asset_id") or (d.get("attachment") or {}).get("id")
        if not asset or not up.get("url"):
            raise TrackerError("plane: the attachment call returned no upload address")
        # The upload policy fixes the order of the fields; the file comes last.
        form = [x for k, v in (up.get("fields") or {}).items() for x in ("--form-string", f"{k}={v}")]
        with tempfile.TemporaryDirectory() as tmp:  # a name with a comma or semicolon would break curl's form syntax
            copy = Path(tmp) / "upload"
            copy.write_bytes(f.read_bytes())
            code, _ = self.curl([*form, "-F", f"file=@{copy}", up["url"]])
        if not 200 <= code < 300:
            raise TrackerError(f"plane: the upload of {rel} failed (HTTP {code})")
        self.call("PATCH", f"{at}{asset}/", {"is_uploaded": True})
        for old in before:
            if (old.get("attributes") or {}).get("name") == f.name and old.get("id"):
                self.call("DELETE", f"{at}{old['id']}/")
        return t

    def check(self):
        """(ok | warn, detail) for the health check: the key works and every status has a state."""
        have = {s.get("name", "").strip().lower() for s in self.states().values()}
        gone = [f"{s} ({n})" for s, n in self.names.items() if n.lower() not in have]
        if gone:
            return "warn", "Plane has no state for " + ", ".join(gone) + ": add it, or set tracker.status_map"
        return "ok", f"Plane answers, {len(have)} states, every status has one"


# ---------- linear and github: calls the agent makes ----------

def result_value(result):
    """The payload of a tool result: MCP content blocks and JSON inside text are unwrapped."""
    for _ in range(4):
        if isinstance(result, dict) and result.get("isError"):
            raise TrackerError(f"the tool call failed: {json.dumps(result.get('content'), ensure_ascii=False)[:200]}")
        if isinstance(result, dict) and isinstance(result.get("content"), list):
            result = result["content"]
        elif isinstance(result, list) and result and all(isinstance(x, dict) and x.get("type") == "text" for x in result):
            result = "".join(x.get("text", "") for x in result)
        elif isinstance(result, str):
            try:
                result = json.loads(result)
            except ValueError:
                raise TrackerError(f"the result is not JSON: {result[:120]!r}")
        else:
            break
    if isinstance(result, dict) and result.get("error"):
        raise TrackerError(f"the tool call failed: {str(result['error'])[:200]}")
    return result


def named(v):
    """A field that is a plain value on one server version and an object on another."""
    return (v.get("name") or v.get("displayName") or v.get("login") or "") if isinstance(v, dict) else v or ""


def rows(d, *keys):
    if isinstance(d, list):
        return d
    for k in keys:
        if isinstance(d, dict) and isinstance(d.get(k), list):
            return d[k]
        if isinstance(d, dict) and isinstance(d.get(k), dict) and isinstance(d[k].get("nodes"), list):
            return d[k]["nodes"]
    raise TrackerError("the result has no list of issues")


class AgentCalls:
    """What Linear and GitHub share. Every method that needs the tracker is a generator."""
    agent_calls = True

    def __init__(self, repo, cfg):
        self.repo, self.cfg = Path(repo), cfg
        self.names = status_names(self.name, cfg)

    def find(self, key):
        hits = [t for t in (yield from self.search(key)) if key in t["links"]]
        return ([t for t in hits if t["status"] != "cancelled"] or hits or [None])[0]

    def link(self, tid, link, verb="Linked"):
        if link.startswith("doc:"):
            t = yield from self.get(tid)
            if link not in t["links"]:
                key, rest = split_key([link] + t["links"])
                lines = meta_lines(key, t["owner"], t["prefix"] if self.name == "linear" else "", rest)
                yield from self.describe(tid, as_markdown(lines, t["body"]), t)
            return task(id=tid)
        yield from self.comment(tid, f"{verb}: {link}" if "://" in link else f"{verb}: `{link}`")
        return task(id=tid)

    def attach(self, tid, path):
        """These servers take no file upload here, so the comment names the file in this repo."""
        return (yield from self.link(tid, repo_file(self.repo, path), "Attached"))


class Linear(AgentCalls):
    name = "linear"
    PRIORITY = {"none": 0, "urgent": 1, "high": 2, "medium": 3, "low": 4}

    def __init__(self, repo, cfg):
        super().__init__(repo, cfg)
        self.team = cfg["tracker"]["linear"]["team"]

    def convert(self, it):
        tid = it.get("identifier") or it.get("id")
        if not isinstance(it, dict) or not tid:
            raise TrackerError("the result is not a Linear issue")
        meta, body = split_meta(it.get("description"))
        state = it.get("state") if it.get("state") is not None else it.get("status")
        group = it.get("statusType") or it.get("stateType") or (state.get("type") if isinstance(state, dict) else "")
        p = it.get("priority")
        p = p.get("value") if isinstance(p, dict) else p
        return task(id=tid, title=it.get("title") or "", status=read_status(self.names, named(state), group),
                    owner=(meta["Owner"] or [named(it.get("assignee"))])[0], due=day(it.get("dueDate")),
                    priority=next((k for k, v in self.PRIORITY.items() if v == (p or 0)), "none"),
                    prefix=(meta["Prefix"] or [""])[0], links=meta["Key"] + meta["Link"],
                    created=day(it.get("createdAt")), updated=day(it.get("updatedAt")), url=it.get("url") or "", body=body)

    def one(self, result):
        d = result_value(result)
        return self.convert(d.get("issue") if isinstance(d, dict) and isinstance(d.get("issue"), dict) else d)

    def pages(self, **extra):
        out, args = [], {"team": self.team, "limit": 100, **extra}
        for _ in range(MAX_PAGES):
            d = result_value((yield "list_issues", dict(args)))
            out += [self.convert(it) for it in rows(d, "issues", "nodes", "results")]
            info = (d.get("pageInfo") or d) if isinstance(d, dict) else {}
            cursor = info.get("endCursor") or info.get("nextCursor") or info.get("cursor")
            if not info.get("hasNextPage") or not cursor:
                return out
            args["cursor"] = cursor
        raise TrackerError(f"more than {MAX_PAGES} pages of issues")

    def all(self, closed=True):
        return (yield from self.pages())

    def search(self, key):
        return (yield from self.pages(query=key))

    def get(self, tid):
        t = self.one((yield "get_issue", {"id": tid}))
        if t["id"] != tid:
            raise TrackerError(f"the result is {t['id']}, not {tid}")
        return t

    def create(self, prefix, title, description, status, owner, due, priority, links):
        check_new(self.cfg, prefix, title)
        key, links = split_key(links)
        args = {"team": self.team, "title": title, "state": self.names[status], "priority": self.PRIORITY[priority],
                "description": as_markdown(meta_lines(key, owner, prefix, links), (description or "").strip())}
        if due:
            args["dueDate"] = due
        return self.one((yield "save_issue", args))

    def save(self, tid, **fields):
        t = self.one((yield "save_issue", {"id": tid, **fields}))
        if t["id"] != tid:
            raise TrackerError(f"the result is {t['id']}, not {tid}")
        return t

    def update_status(self, tid, status, note=None):
        t = yield from self.save(tid, state=self.names[status])
        if t["status"] != status and self.names[t["status"]] != self.names[status]:
            raise TrackerError(f"{tid} is {t['status']}, not {status}")
        if note:
            yield from self.comment(tid, f"{status}: {note}")
        return {**t, "status": status}

    def set_due(self, tid, due):
        t = yield from self.save(tid, dueDate=due or None)
        if t["due"] != due:
            raise TrackerError(f"the due date of {tid} is {t['due'] or 'none'}, not {due or 'none'}")
        return t

    def describe(self, tid, text, t):
        yield from self.save(tid, description=text)

    def comment(self, tid, text):
        result_value((yield "save_comment", {"issueId": tid, "body": text}))


class GitHub(AgentCalls):
    name = "github"
    OURS = re.compile(r"(?:due|priority|prefix):")
    DUE = re.compile(r"\n*<!-- due: (\d{4}-\d\d-\d\d) -->")

    def __init__(self, repo, cfg):
        super().__init__(repo, cfg)
        owner, name = cfg["tracker"]["github"]["repo"].split("/")
        self.where = {"owner": owner, "repo": name}

    def number(self, tid):
        m = re.fullmatch(r"GH-(\d+)", tid)
        if not m:
            raise TrackerError(f"{tid} is not a GitHub task ID (GH-<number>)")
        return int(m.group(1))

    def convert(self, it):
        if not isinstance(it, dict) or not it.get("number"):
            raise TrackerError("the result is not a GitHub issue")
        labels = [named(x) for x in it.get("labels") or []]

        def tagged(kind):
            return next((x.split(":", 1)[1] for x in labels if x.startswith(kind + ":")), "")
        raw = it.get("body") or ""
        marker = self.DUE.search(raw)
        meta, body = split_meta(self.DUE.sub("", raw))
        closed = (it.get("state") or "").lower() == "closed"
        if closed:
            dropped = self.names["cancelled"] in labels or (it.get("state_reason") or "").lower() in ("not_planned", "duplicate")
            status = "cancelled" if dropped else "done"
        else:
            status = next((s for s in ("blocked", "in-progress", "backlog", "todo") if self.names[s] in labels), "todo")
        return task(id=f"GH-{it['number']}", title=it.get("title") or "", status=status,
                    owner=(meta["Owner"] or [named((it.get("assignees") or [""])[0])])[0],
                    due=day(tagged("due")) or (marker.group(1) if marker else ""),
                    priority=tagged("priority") if tagged("priority") in tasks.PRIORITIES else "none", prefix=tagged("prefix"),
                    links=meta["Key"] + meta["Link"], created=day(it.get("created_at")), updated=day(it.get("updated_at")),
                    url=it.get("html_url") or "", body=body, labels=labels)

    def all(self, closed=True):
        out, args = [], {**self.where, "perPage": 100, **({} if closed else {"state": "OPEN"})}
        for _ in range(MAX_PAGES):
            d = result_value((yield "list_issues", dict(args)))
            got = rows(d, "issues", "items")
            out += [self.convert(it) for it in got if not it.get("pull_request")]
            info = (d.get("pageInfo") or {}) if isinstance(d, dict) else {}
            if not info and len(got) >= 100:
                raise TrackerError("the list may be cut at 100 issues: pass the whole result, with its pageInfo")
            if not info.get("hasNextPage"):
                return out
            args["after"] = info.get("endCursor")
        raise TrackerError(f"more than {MAX_PAGES} pages of issues")

    def search(self, key):
        q = f'repo:{self.where["owner"]}/{self.where["repo"]} is:issue in:body "{key}"'
        d = result_value((yield "search_issues", {"query": q, "perPage": 100}))
        return [self.convert(it) for it in rows(d, "items", "issues")]

    def get(self, tid):
        t = self.convert(result_value((yield "issue_read", {"method": "get", **self.where, "issue_number": self.number(tid)})))
        if t["id"] != tid:
            raise TrackerError(f"the result is {t['id']}, not {tid}")
        return t

    def written(self, result):
        """The ID in a write's result. Some versions answer with the issue, others with its address."""
        d = result_value(result)
        d = d if isinstance(d, dict) else {}
        m = re.search(r"/issues/(\d+)", str(d.get("html_url") or d.get("url") or d.get("URL") or ""))
        if not d.get("number") and not m:
            raise TrackerError("the result names no issue")
        return f"GH-{d.get('number') or m.group(1)}"

    def update(self, t, **fields):
        tid = self.written((yield "issue_write", {"method": "update", **self.where, "issue_number": self.number(t["id"]), **fields}))
        if tid != t["id"]:
            raise TrackerError(f"the result is {tid}, not {t['id']}")

    def text(self, lines, body, due):
        return as_markdown(lines, body) + (f"\n\n<!-- due: {due} -->" if due else "")

    def create(self, prefix, title, description, status, owner, due, priority, links):
        check_new(self.cfg, prefix, title)
        key, links = split_key(links)
        labels = [x for x in (f"prefix:{prefix}", f"priority:{priority}", f"due:{due}" if due else "", self.names[status]) if x]
        body = self.text(meta_lines(key, owner, "", links), (description or "").strip(), due)
        tid = self.written((yield "issue_write", {"method": "create", **self.where, "title": title, "body": body, "labels": labels}))
        t = task(id=tid, title=title, status=status, owner=owner, due=due, priority=priority, prefix=prefix,
                 links=([key] if key else []) + links, body=(description or "").strip(), labels=labels)
        if status in tasks.CLOSED:  # an issue is always born open
            yield from self.close(t, status, labels)
        return t

    def close(self, t, status, labels):
        reason = "not_planned" if status == "cancelled" else "completed"
        yield from self.update(t, state="closed", state_reason=reason, labels=labels)

    def update_status(self, tid, status, note=None):
        t = yield from self.get(tid)
        labels = [x for x in t["labels"] if x not in self.names.values()] + ([self.names[status]] if self.names[status] else [])
        if status in tasks.CLOSED:
            yield from self.close(t, status, labels)
        else:
            yield from self.update(t, state="open", labels=labels)
        if note:
            yield from self.comment(tid, f"{status}: {note}")
        return {**t, "status": status}

    def set_due(self, tid, due):
        t = yield from self.get(tid)
        labels = [x for x in t["labels"] if not x.startswith("due:")] + ([f"due:{due}"] if due else [])
        key, links = split_key(t["links"])
        yield from self.update(t, labels=labels, body=self.text(meta_lines(key, t["owner"], "", links), t["body"], due))
        return {**t, "due": due}

    def describe(self, tid, text, t):
        yield from self.update(t, body=text + (f"\n\n<!-- due: {t['due']} -->" if t["due"] else ""))

    def comment(self, tid, text):
        result_value((yield "add_issue_comment", {**self.where, "issue_number": self.number(tid), "body": text}))


REMOTE = {"plane": Plane, "linear": Linear, "github": GitHub}
