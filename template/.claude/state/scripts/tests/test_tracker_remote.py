"""Tests for the plane, linear and github backends of tracker.py. Nothing here uses the network:
Plane is a mock HTTP server on 127.0.0.1, Linear and GitHub are the sample results in recorded/.

Run:  python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import os_fixture as F

KEY = "test-key"
STATES = [("s1", "Backlog", "backlog"), ("s2", "Todo", "unstarted"), ("s3", "In Progress", "started"),
          ("s4", "Done", "completed"), ("s5", "Cancelled", "cancelled")]


class RemoteCase(unittest.TestCase):
    tracker_cfg = {}

    def setUp(self):
        # The mock server is on this machine: reach it directly, whatever proxy is configured.
        direct = mock.patch.dict(os.environ, NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        direct.start()
        self.addCleanup(direct.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "acme-os"
        F.write_config(self.repo, tracker=self.config())

    def config(self):
        return self.tracker_cfg

    def run_tracker(self, *args, code=0, stdin=None):
        env = {**os.environ, "OS_REPO": str(self.repo), "PYTHONDONTWRITEBYTECODE": "1", "PLANE_API_KEY": KEY,
               "OS_TRACKER_BACKOFF": "0"}
        p = subprocess.run([sys.executable, str(F.SCRIPTS / "tracker.py"), *args], capture_output=True, text=True,
                           env=env, cwd="/tmp", input=stdin)
        self.assertEqual(code, p.returncode, p.stdout + p.stderr)
        self.err = p.stderr
        return p.stdout if code in (0, 3) else p.stderr

    def page(self):
        p = self.repo / "wiki/states/active-tasks.md"
        p.parent.mkdir(parents=True)
        p.write_text("---\nlast_refresh: 2031-01-01\n---\n### Active\n\n| ID | Title |\n|---|---|\n| old | row |\n")
        return p


# ---------- plane ----------

class MockPlane(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.items, self.comments, self.files, self.uploads, self.log = [], [], {}, [], []
        self.states, self.page_size, self.fail, self.rival = list(STATES), 2, [], None

    def add(self, **kw):
        n = len(self.items) + 1
        it = {"id": f"item-{n}", "description_html": "<p></p>", "priority": "none", "state": "s2", "target_date": None,
              "external_id": None, "created_at": f"2031-01-0{min(n, 9)}T09:00:00Z", "updated_at": "2031-01-09T09:00:00Z", **kw}
        self.items.append(it)
        return it


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, data=None):
        body = b"" if data is None else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_any(self):
        s, url = self.server, urlparse(self.path)
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        s.log.append((self.command, url.path))
        if url.path == "/upload":
            s.uploads.append(raw)
            return self.reply(204)
        if self.headers.get("X-API-Key") != KEY:
            return self.reply(401, {"error": "no"})
        if s.fail:
            return self.reply(s.fail.pop(0), {"error": "x"})
        path = url.path.split(f"/api/v1/workspaces/acme/projects/{F.PLANE_PROJECT}/", 1)[-1].strip("/").split("/")
        data = json.loads(raw) if raw else {}
        if path == ["states"]:
            return self.paged([{"id": i, "name": n, "group": g} for i, n, g in s.states], url)
        if path == ["work-items"] and self.command == "GET":
            return self.paged(s.items, url)
        if path == ["work-items"]:
            if s.rival:  # another chat takes the same number a moment earlier
                s.add(name=f"[{s.rival}] Rival")
                s.rival = None
            return self.reply(201, s.add(**data))
        it = next(i for i in s.items if i["id"] == path[1])
        if path[2:] == ["comments"]:
            s.comments.append(data["comment_html"])
            return self.reply(201, {})
        if path[2:] == ["attachments"] and self.command == "GET":
            return self.reply(200, [{"id": k, "attributes": {"name": v}} for k, v in s.files.items()])
        if path[2:] == ["attachments"]:
            n = f"f{len(s.log)}"
            s.files[n] = data["name"]
            return self.reply(200, {"asset_id": n, "upload_data": {
                "url": f"http://127.0.0.1:{s.server_port}/upload", "fields": {"key": "@/etc/hostname", "policy": "p;q"}}})
        if path[2:3] == ["attachments"]:
            if self.command == "DELETE":
                del s.files[path[3]]
            return self.reply(204)
        it.update(data)
        self.reply(200, it)

    do_GET = do_POST = do_PATCH = do_DELETE = handle_any

    def paged(self, rows, url):
        at = int(parse_qs(url.query).get("cursor", ["0"])[0])
        end = at + self.server.page_size
        self.reply(200, {"results": rows[at:end], "next_page_results": end < len(rows), "next_cursor": str(end)})


class TestPlane(RemoteCase):
    def config(self):
        self.srv = MockPlane()
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        return {"backend": "plane", "plane": {"workspace": "acme", "project_id": F.PLANE_PROJECT,
                                              "api": f"http://127.0.0.1:{self.srv.server_port}/api/v1"}}

    def create(self, *args):
        return re.search(r"ok (\S+)", self.run_tracker("create", *args)).group(1)

    def test_create_numbers_the_task_and_fills_every_field(self):
        for n in (1, 2, 7):
            self.srv.add(name=f"[SALES-00{n}] Old")
        tid = self.create("--title", "Pilot <terms>", "--prefix", "SALES", "--due", "2031-02-01", "--owner", "Ada",
                          "--priority", "high", "--key", "doc:pilot-terms", "--link", "work/sales/a.md",
                          "--description", "Agree & sign.\n\nSecond.")
        self.assertEqual("SALES-008", tid)
        it = self.srv.items[-1]
        self.assertEqual(("[SALES-008] Pilot <terms>", "doc:pilot-terms", "s2", "high", "2031-02-01"),
                         tuple(it[k] for k in ("name", "external_id", "state", "priority", "target_date")))
        t = json.loads(self.run_tracker("get", tid, "--json"))
        self.assertEqual(("Pilot <terms>", "todo", "Ada", "SALES", ["doc:pilot-terms", "work/sales/a.md"], "Agree & sign.\nSecond."),
                         tuple(t[k] for k in ("title", "status", "owner", "prefix", "links", "body")))
        self.assertFalse((self.repo / "tasks").exists())

    def test_key_is_idempotent_across_pages(self):
        self.srv.add(name="[PM-001] Doc", external_id="doc:brief")
        for n in range(5):
            self.srv.add(name=f"[PM-01{n}] Other")
        self.assertIn("ok PM-001 exists", self.run_tracker("create", "--title", "New", "--key", "doc:brief"))
        self.assertEqual(6, len(self.srv.items))
        self.assertIn("none for", self.run_tracker("find", "--key", "doc:none", code=1))

    def test_two_chats_with_one_number_the_older_keeps_it(self):
        self.srv.rival = "PM-001"
        self.assertEqual("PM-002", self.create("--title", "Mine"))
        self.assertEqual(["[PM-001] Rival", "[PM-002] Mine"], [i["name"] for i in self.srv.items])

    def test_updates(self):
        it = self.srv.add(name="[PM-001] T", description_html="<p>Human <b>text</b></p>")
        self.run_tracker("update-status", "PM-001", "in-progress", "--note", "first call")
        self.assertEqual(("s3", ["<p>todo -&gt; in-progress: first call</p>"]), (it["state"], self.srv.comments))
        self.run_tracker("set-due", "PM-001", "2031-03-01")
        self.assertEqual("2031-03-01", it["target_date"])
        self.run_tracker("set-due", "PM-001", "none")
        self.assertIsNone(it["target_date"])
        self.run_tracker("link-doc", "PM-001", "https://example.com/a")
        self.run_tracker("link-doc", "PM-001", "https://example.com/a")
        self.run_tracker("link-doc", "PM-001", "work/b.md")
        self.run_tracker("link-doc", "PM-001", "doc:b")
        self.assertEqual("<p>Link: https://example.com/a<br/>Link: `work/b.md`</p><p>Human <b>text</b></p>", it["description_html"])
        self.assertEqual("doc:b", it["external_id"])

    def test_cancel_reads_back(self):
        it = self.srv.add(name="[PM-001] T")
        self.assertIn("cancelled (read back)", self.run_tracker("cancel", "PM-001", "--reason", "no budget"))
        self.assertEqual("s5", it["state"])

    def test_a_status_without_a_state_is_an_error_until_it_is_mapped(self):
        it = self.srv.add(name="[PM-001] T")
        self.assertIn("no state 'Blocked'", self.run_tracker("update-status", "PM-001", "blocked", code=2))
        cfg = json.loads((self.repo / ".claude/os.config.json").read_text())["tracker"]
        F.write_config(self.repo, tracker={**cfg, "status_map": {"blocked": "In Progress"}})
        self.run_tracker("update-status", "PM-001", "blocked")
        self.assertEqual("s3", it["state"])

    def test_attach_uploads_a_copy_and_replaces_the_old_one(self):
        self.srv.add(name="[PM-001] T")
        self.srv.files = {"old": "a.md", "other": "b.md"}
        (self.repo / "work").mkdir()
        (self.repo / "work/a.md").write_text("content of a")
        self.run_tracker("attach", "PM-001", "work/a.md")
        self.assertIn(b"content of a", self.srv.uploads[0])
        self.assertIn(b"@/etc/hostname", self.srv.uploads[0], "a field value is sent as text, never read as a file")
        self.assertEqual(["a.md", "b.md"], sorted(self.srv.files.values()))
        self.assertNotIn("old", self.srv.files)
        self.assertIn("outside this repo", self.run_tracker("attach", "PM-001", "../x", code=2))

    def test_view_and_items_made_by_hand(self):
        page = self.page()
        self.srv.add(name="[PM-001] Open")
        self.srv.add(name="[PM-002] Closed", state="s4")
        self.srv.add(name="Made in Plane")
        self.run_tracker("view", "--write")
        self.assertIn("1 item(s) without an [ID]", self.err)
        self.assertIn("| PM-001 | Open | PM | todo (none) | 2031-01-01 |", page.read_text())
        self.assertNotIn("PM-002", page.read_text())

    def test_failures_are_named_and_a_rate_limit_is_retried(self):
        self.srv.add(name="[PM-001] T")
        self.srv.fail = [429, 429]
        self.assertIn("PM-001", self.run_tracker("list"))
        self.srv.fail = [500]
        self.assertIn("HTTP 500", self.run_tracker("list", code=2))
        self.srv.fail = [403]
        self.assertIn("key is missing or has no access", self.run_tracker("list", code=2))
        self.srv.fail = [429] * 4
        self.assertIn("HTTP 429", self.run_tracker("create", "--title", "x", code=2))
        self.assertEqual(1, len(self.srv.items))

    def test_health(self):
        os.environ["PLANE_API_KEY"] = KEY
        self.addCleanup(os.environ.pop, "PLANE_API_KEY")
        H = F.load("health_check", self.repo)
        self.assertEqual("ok", H.check_tracker(network=False)[0])
        self.assertEqual([], self.srv.log)
        self.assertEqual("warn", H.check_tracker()[0])
        self.assertIn("blocked", H.check_tracker()[1])
        self.srv.states.append(("s6", "Blocked", "started"))
        self.assertEqual("ok", H.check_tracker()[0])
        self.srv.fail = [401]
        self.assertEqual("fail", H.check_tracker()[0])


# ---------- linear and github ----------

class AgentCase(RemoteCase):
    CREATE = ("create", "--title", "Pilot terms", "--prefix", "SALES", "--status", "in-progress", "--owner", "Ada", "--due",
              "2031-02-01", "--priority", "high", "--key", "doc:pilot-terms", "--link",
              "work/sales/deliverables/pilot-terms.md", "--description", "Agree the pilot.")

    def play(self, recorded, *args, code=0):
        """Run an operation, check each call it asks for, and hand in the sample results."""
        steps = json.loads((Path(__file__).parent / f"recorded/{recorded}.json").read_text())
        out = self.run_tracker(*args, code=3)
        for n, step in enumerate(steps):
            self.assertTrue(out.startswith("TRACKER: agent-call "), out)
            call = json.loads(out.split("agent-call ", 1)[1])
            self.assertEqual(step["tool"], call["tool"])
            self.assertEqual(step["arguments"], {k: call["arguments"].get(k) for k in step["arguments"]})
            out = self.run_tracker("confirm", call["intent"], "-", stdin=json.dumps(step["result"]),
                                   code=code if n == len(steps) - 1 else 3)
        self.assertEqual([], self.intents())
        return out

    def intents(self):
        return sorted(p.stem for p in (self.repo / ".claude/state/tracker-intents").glob("*.json"))


class TestLinear(AgentCase):
    tracker_cfg = {"backend": "linear", "linear": {"team": "Acme"}}

    def test_create_looks_for_the_key_first(self):
        self.assertIn("TRACKER: ok ACME-12 created", self.play("linear_create", *self.CREATE))

    def test_list_reads_every_page(self):
        ts = json.loads(self.play("linear_list", "list", "--json"))
        self.assertEqual([("ACME-12", "in-progress", "Ada", "SALES", "high"), ("ACME-14", "in-progress", "Lin Dev", "", "none")],
                         [tuple(t[k] for k in ("id", "status", "owner", "prefix", "priority")) for t in ts])
        self.assertEqual("Agree the pilot.", ts[0]["body"])

    def test_view_links_to_the_issue(self):
        page = self.page()
        self.play("linear_list", "view", "--write")
        self.assertIn("| [ACME-12](https://linear.app/acme/issue/ACME-12) | Pilot terms | SALES |", page.read_text())

    def test_cancel_reads_back(self):
        self.assertIn("cancelled (read back)", self.play("linear_cancel", "cancel", "ACME-12", "--reason", "no budget"))

    def test_a_key_goes_into_the_description(self):
        self.assertIn("ok ACME-12", self.play("linear_link", "link-doc", "ACME-12", "doc:pilot-terms"))


class TestGitHub(AgentCase):
    tracker_cfg = {"backend": "github", "github": {"repo": "acme-robotics/ops"}}

    def test_create_puts_the_date_in_a_label_and_a_marker(self):
        self.assertIn("TRACKER: ok GH-12 created", self.play("github_create", *self.CREATE))

    def test_list_reads_labels_and_markers(self):
        ts = json.loads(self.play("github_list", "list", "--json"))
        self.assertEqual([("GH-12", "in-progress", "Ada", "2031-02-01", "high"), ("GH-14", "todo", "lin-dev", "2031-03-01", "none")],
                         [tuple(t[k] for k in ("id", "status", "owner", "due", "priority")) for t in ts])

    def test_cancel_closes_the_issue_and_keeps_other_labels(self):
        self.assertIn("cancelled (read back)", self.play("github_cancel", "cancel", "GH-12", "--reason", "no budget"))

    def test_set_due_changes_label_and_marker(self):
        self.assertIn("due 2031-03-01", self.play("github_set_due", "set-due", "GH-12", "2031-03-01"))

    def test_link_doc_posts_a_comment(self):
        self.play("github_link", "link-doc", "GH-12", "work/sales/reference/icp.md")

    def test_a_list_that_may_be_cut_is_refused(self):
        call = json.loads(self.run_tracker("list", code=3).split("agent-call ", 1)[1])
        cut = [{"number": n, "title": "T", "state": "open"} for n in range(1, 101)]
        self.assertIn("cut at 100", self.run_tracker("confirm", call["intent"], json.dumps(cut), code=2))


class TestIntents(AgentCase):
    tracker_cfg = {"backend": "linear", "linear": {"team": "Acme"}}

    def test_nothing_is_done_before_the_result_and_a_bad_result_keeps_the_call_open(self):
        out = self.run_tracker("create", "--title", "x", code=3)
        self.assertNotIn("TRACKER: ok", out)
        name = self.intents()[0]
        self.assertTrue(name.startswith("w-"))
        for bad in ("nonsense", '{"isError": true, "content": []}', '{"error": "denied"}', "{}", "[]", '"text"', "null"):
            self.assertIn("TRACKER: error", self.run_tracker("confirm", name, bad, code=2), bad)
        self.assertEqual([name], self.intents())
        self.assertIn(name, self.run_tracker("pending"))
        self.run_tracker("drop", name)
        self.assertEqual("no open agent calls", self.run_tracker("pending").strip())
        self.assertIn("no open intent", self.run_tracker("confirm", name, "{}", code=2))
        self.assertIn("not an intent", self.run_tracker("confirm", "../../x", "{}", code=2))

    def test_the_same_write_twice_is_one_intent(self):
        first = self.run_tracker("create", "--title", "x", code=3)
        self.assertEqual(first, self.run_tracker("create", "--title", "x", code=3))
        self.assertEqual(1, len(self.intents()))

    def test_health_reports_open_writes_only(self):
        self.run_tracker("list", code=3)
        H = F.load("health_check", self.repo)
        self.assertEqual("ok", H.check_tracker()[0])
        self.run_tracker("create", "--title", "x", code=3)
        self.assertEqual("warn", H.check_tracker()[0])

    def test_an_answer_about_another_issue_is_refused(self):
        name = json.loads(self.run_tracker("get", "ACME-9", code=3).split("agent-call ", 1)[1])["intent"]
        other = {"id": "ACME-8", "title": "T", "status": "Todo"}
        self.assertIn("ACME-8, not ACME-9", self.run_tracker("confirm", name, json.dumps(other), code=2))


if __name__ == "__main__":
    unittest.main()
