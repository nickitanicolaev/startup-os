"""Tests for os_config.py, tasks.py and tracker.py (the in-house task backend).

Run:  python3 -m unittest discover -s .claude/state/scripts/tests -v
Commands run as subprocesses in a real git repository under a temp folder.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import os_fixture as F

TEMP = re.compile(r"[A-Z]+-new-[a-z2-7]{6}")
VIEW = "wiki/states/active-tasks.md"


def git(repo, *args):
    ident = {f"GIT_{who}_{what}": val for who in ("AUTHOR", "COMMITTER")
             for what, val in (("NAME", "T"), ("EMAIL", "t@example.com"))}
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env={**os.environ, **ident}).stdout.strip()


class RepoCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "acme-os"
        F.write_config(self.repo)
        git(self.repo, "init", "-q")

    def script(self, name, *args, repo=None):
        env = {**os.environ, "OS_REPO": str(repo or self.repo), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run([sys.executable, str(F.SCRIPTS / f"{name}.py"), *args], capture_output=True,
                              text=True, env=env, cwd="/tmp")

    def tracker(self, *args, code=0, repo=None):
        p = self.script("tracker", *args, repo=repo)
        self.assertEqual(code, p.returncode, p.stdout + p.stderr)
        return p.stdout if code == 0 else p.stderr

    def create(self, title="Call Globex", *args, repo=None):
        return TEMP.search(self.tracker("create", "--title", title, *args, repo=repo)).group(0)

    def task(self, tid):
        return json.loads(self.tracker("get", tid, "--json"))


class TestTracker(RepoCase):
    def test_create_writes_one_file_with_every_field(self):
        tid = self.create('Call "Globex": pilot', "--prefix", "SALES", "--due", "2031-02-01", "--owner", "Ada",
                          "--description", "Ask about the pilot.\n\nSecond paragraph.", "--priority", "high")
        self.assertTrue(tid.startswith("SALES-new-"))
        t = self.task(tid)
        self.assertEqual(('Call "Globex": pilot', "todo", "Ada", "2031-02-01", "high", "SALES"),
                         tuple(t[k] for k in ("title", "status", "owner", "due", "priority", "prefix")))
        self.assertIn("Second paragraph.", t["body"])
        self.assertRegex(t["body"], r"## Log\n\n- \d{4}-\d\d-\d\d: created \(todo\)")
        self.assertEqual([f"{tid}.md"], [p.name for p in (self.repo / "tasks").iterdir()])

    def test_key_makes_create_idempotent(self):
        first = self.create("Pilot terms", "--key", "doc:pilot-terms", "--link", "work/sales/deliverables/pilot-terms.md")
        again = self.tracker("create", "--title", "Another title", "--key", "doc:pilot-terms")
        self.assertIn(f"TRACKER: ok {first} exists", again)
        self.assertIn(first, self.tracker("find", "--key", "doc:pilot-terms"))
        self.assertIn("none for", self.tracker("find", "--key", "doc:other", code=1))

    def test_updates_are_logged(self):
        tid = self.create()
        self.tracker("update-status", tid, "in-progress", "--note", "first call\nbooked")
        self.tracker("set-due", tid, "2031-03-01")
        self.tracker("set-due", tid, "none")
        self.tracker("link-doc", tid, "https://example.com/brief")
        self.tracker("link-doc", tid, "https://example.com/brief")
        t = self.task(tid)
        self.assertEqual(("in-progress", "", ["https://example.com/brief"]), (t["status"], t["due"], t["links"]))
        log = t["body"].split("## Log")[1]
        for line in ("todo -> in-progress: first call booked", "due none -> 2031-03-01", "due 2031-03-01 -> none"):
            self.assertIn(line, log)
        self.assertEqual(1, log.count("linked https://example.com/brief"))

    def test_attach_needs_a_file_in_the_repo(self):
        tid = self.create()
        (self.repo / "work").mkdir()
        (self.repo / "work/a.md").write_text("x")
        self.tracker("attach", tid, "work/a.md")
        self.assertEqual(["work/a.md"], self.task(tid)["links"])
        self.assertIn("does not exist", self.tracker("attach", tid, "work/b.md", code=2))
        self.assertIn("outside this repo", self.tracker("attach", tid, "../x.md", code=2))

    def test_cancel_reads_back_and_keeps_the_file(self):
        tid = self.create()
        self.assertIn("cancelled (read back)", self.tracker("cancel", tid, "--reason", "no budget"))
        self.assertEqual("cancelled", self.task(tid)["status"])
        self.assertEqual("no tasks", self.tracker("list").strip())
        self.assertIn(tid, self.tracker("list", "--all"))

    def test_list_due_covers_overdue_and_skips_closed(self):
        day = lambda n: (datetime.datetime.now(datetime.timezone.utc).date() + datetime.timedelta(days=n)).isoformat()
        late, soon, far, done = (self.create(t, "--due", day(n)) for t, n in
                                 (("late", -3), ("soon", 2), ("far", 30), ("done", 1)))
        self.create("undated")
        self.tracker("update-status", done, "done")
        ids = [t["id"] for t in json.loads(self.tracker("list-due", "--within", "7", "--json"))]
        self.assertEqual([late, soon], ids)

    def test_bad_input_is_refused(self):
        self.assertIn("not in tracker.prefixes", self.tracker("create", "--title", "x", "--prefix", "ZZ", code=2))
        self.assertIn("empty title", self.tracker("create", "--title", " ", code=2))
        self.assertIn("YYYY-MM-DD", self.tracker("create", "--title", "x", "--due", "Friday", code=2))
        self.assertIn("no task", self.tracker("get", "PM-404", code=2))
        self.assertFalse((self.repo / "tasks").exists())

    def test_a_backend_without_its_settings_stops_instead_of_writing_here(self):
        for name, key in (("plane", "workspace"), ("linear", "team"), ("github", "repo")):
            F.write_config(self.repo, tracker={"backend": name})
            self.assertIn(f"tracker.{name}.{key} is missing", self.tracker("create", "--title", "x", code=2))
        self.assertFalse((self.repo / "tasks").exists())

    def test_view_rebuilds_only_the_active_table(self):
        page = self.repo / VIEW
        page.parent.mkdir(parents=True)
        page.write_text("---\nlast_refresh: 2031-01-01\n---\n# T\n\n### Active (open only, summary)\n\n| ID | Title | Specialty "
                        "| Status | Opened | Owner | Summary |\n|---|---|---|---|---|---|---|\n| old | row |\n\n### Stale items\n\nNone.\n")
        tid = self.create("Compare A | B", "--description", " ".join(["word"] * 60))
        self.tracker("view", "--write")
        text = page.read_text()
        self.assertNotIn("| old | row |", text)
        self.assertIn(f"| [{tid}](../../tasks/{tid}.md) | Compare A \\| B | PM | todo (medium) |", text)
        self.assertEqual(40, text.count("word"))
        self.assertIn("\n\n### Stale items\n\nNone.\n", text)
        self.assertNotIn("last_refresh: 2031-01-01", text)


class TestAssignAndCheck(RepoCase):
    def test_two_branches_fold_into_unique_ids(self):
        self.create("first")
        self.assertEqual(0, self.script("tasks", "assign").returncode)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "base")
        base = git(self.repo, "branch", "--show-current")
        ids = []
        for chat in ("a", "b"):
            git(self.repo, "checkout", "-q", "-b", f"claude/{chat}", base)
            tid = self.create(f"task of chat {chat}")
            note = self.repo / f"wiki/{chat}.md"
            note.parent.mkdir(exist_ok=True)
            note.write_text(f"See [{tid}](../tasks/{tid}.md).\n")
            git(self.repo, "add", "-A")
            git(self.repo, "commit", "-qm", chat)
            ids.append(tid)
        git(self.repo, "checkout", "-q", base)
        git(self.repo, "merge", "-q", "--no-edit", "claude/a")
        git(self.repo, "merge", "-q", "--no-edit", "claude/b")
        self.assertEqual(1, self.script("tasks", "check", "--final").returncode)
        p = self.script("tasks", "assign")
        self.assertEqual(0, p.returncode, p.stderr)
        self.assertEqual(["PM-001.md", "PM-002.md", "PM-003.md"], sorted(x.name for x in (self.repo / "tasks").iterdir()))
        links = {(self.repo / f"wiki/{c}.md").read_text() for c in "ab"}
        self.assertEqual({f"See [PM-00{n}](../tasks/PM-00{n}.md).\n" for n in (2, 3)}, links)
        p = self.script("tasks", "check", "--final")
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)

    def test_raw_is_never_rewritten_and_a_closed_number_is_not_reused(self):
        self.create("one")
        self.script("tasks", "assign")
        self.tracker("cancel", "PM-001")
        tid = self.create("two")
        (self.repo / "raw").mkdir()
        (self.repo / "raw/note.md").write_text(tid)
        self.script("tasks", "assign")
        self.assertEqual("two", self.task("PM-002")["title"])
        self.assertEqual(tid, (self.repo / "raw/note.md").read_text())

    def test_duplicates_and_malformed_files_fail(self):
        self.create("one")
        self.script("tasks", "assign")
        self.assertEqual(0, self.script("tasks", "check").returncode)
        one = self.repo / "tasks/PM-001.md"
        (self.repo / "tasks/PM-0001.md").write_text(one.read_text())
        p = self.script("tasks", "check")
        self.assertEqual(1, p.returncode)
        self.assertIn("duplicate task ID", p.stdout + p.stderr)
        self.assertNotEqual(0, self.script("tasks", "assign").returncode)
        (self.repo / "tasks/PM-0001.md").write_text("no frontmatter\n")
        self.assertEqual(1, self.script("tasks", "check").returncode)


class TestRegisterCreatesTheTask(RepoCase):
    def test_pointer_carries_the_task_id_and_a_rerun_creates_nothing(self):
        for rel, text in (("work/sales/deliverables/2031-01-02-pilot-terms.md", "# Pilot terms\n"),
                          ("wiki/index.md", "# Index\n\n## Synthesis (0)\n\n### Sales (0)\n\n## How to read this index\n"),
                          ("wiki/log.md", "# Log\n")):
            p = self.repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        args = ("work/sales/deliverables/2031-01-02-pilot-terms.md", "--title", "Pilot terms", "--intent", "Agree the pilot.")
        for _ in range(2):
            p = self.script("register_pointer", *args)
            self.assertEqual(0, p.returncode, p.stderr)
        tasks = json.loads(self.tracker("list", "--json"))
        self.assertEqual(1, len(tasks))
        self.assertIn("doc:pilot-terms", tasks[0]["links"])
        self.assertIn(f"task_id: {tasks[0]['id']}\n", (self.repo / "wiki/pointers/pilot-terms-status.md").read_text())


class TestOsConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = F.load("os_config", F.ROOT)

    def load(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".claude/os.config.json"
            p.parent.mkdir()
            p.write_text(text if isinstance(text, str) else json.dumps(text))
            return self.C.load(d)

    def test_missing_and_broken_files_give_defaults_and_a_reason(self):
        cfg, err = self.C.load("/nonexistent")
        self.assertEqual(self.C.DEFAULTS, cfg)
        self.assertIn("missing", err)
        self.assertIn("not readable JSON", self.load("{nope")[1])

    def test_valid_config_is_merged_over_the_defaults(self):
        cfg, err = self.load({"schema_version": 1, "company": {"name": "Acme"}, "founder": {"name": "Ada Example"}})
        self.assertIsNone(err)
        self.assertEqual(("Acme PM", "inhouse", False), (cfg["company"]["persona"], cfg["tracker"]["backend"], cfg["router"]["enabled"]))
        self.assertEqual("Ada", self.C.founder(cfg))

    def test_each_problem_is_named(self):
        for over, want in (({"schema_version": 2}, "schema_version"), ({"company": {"name": ""}}, "company.name"),
                           ({"timezone": "Mars/Base"}, "timezone"), ({"dev_repo": "acme-app"}, "dev_repo"),
                           ({"protected_people": [{"name": "Grace"}]}, "tokens"), ({"tracker": {"backend": "paper"}}, "backend"),
                           ({"tracker": {"api_key": "abc"}}, "looks like a secret"),
                           ({"tracker": {"status_map": {"doing": "Doing"}}}, "status_map"),
                           ({"tracker": {"backend": "github", "github": {"repo": "acme"}}}, "tracker.github.repo"),
                           ({"tracker": {"backend": "plane", "plane": {"workspace": "acme", "project_id": F.PLANE_PROJECT,
                                                                       "api": "http://acme.example.com"}}}, "https"), ({"company": "Acme"}, "must be an object")):
            cfg, err = self.load({**F.CONFIG, **over})
            self.assertIn(want, err or "", over)
            self.assertEqual(self.C.DEFAULTS, cfg)

    def test_tokens_match_whole_words(self):
        rx = self.C.token_re(["ada"])
        for s, hit in (("ada-memo.md", True), ("make_ADA_pdf.py", True), ("for Ada.", True), ("adapter.py", False), ("canada", False)):
            self.assertEqual(hit, bool(rx.search(s)), s)

    def test_origin_url_names_exactly_the_repo(self):
        for url, hit in ((f"https://github.com/{F.DEV_SLUG}.git", True), (f"git@example.com:{F.DEV_SLUG}.git", True),
                         (f"http://127.0.0.1:80/git/{F.DEV_SLUG}/", True), (f"https://github.com/{F.DEV_SLUG}-old", False),
                         (f"https://github.com/x{F.DEV_SLUG}", False), ("", False)):
            self.assertEqual(hit, self.C.url_is(url, F.DEV_SLUG), url)


if __name__ == "__main__":
    unittest.main()
