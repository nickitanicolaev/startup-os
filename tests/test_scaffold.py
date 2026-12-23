"""Scaffold a throwaway startup and hold it to every mechanical check.

Run from the startup-os root: python3 -m unittest discover
The network stays off: the throwaway repository has no remote, and proxies point to a closed port.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import scaffold

ROOT = Path(__file__).resolve().parents[1]
ANSWERS = ROOT / "tests/fixtures/answers.json"
SCRIPTS = ".claude/state/scripts"
OFF = "http://127.0.0.1:9"


def env(**extra):
    drop = ("OS_REPO", "OS_DEV_REPO", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PID", "CLAUDE_PROJECT_DIR")
    e = {k: v for k, v in os.environ.items() if k not in drop}
    for who in ("AUTHOR", "COMMITTER"):
        e[f"GIT_{who}_NAME"], e[f"GIT_{who}_EMAIL"] = "Test", "test@example.com"
    e.update(HTTP_PROXY=OFF, HTTPS_PROXY=OFF, http_proxy=OFF, https_proxy=OFF, PYTHONDONTWRITEBYTECODE="1")
    e.update(extra)
    return e


def run(cmd, cwd, stdin=None, **extra):
    return subprocess.run(cmd, cwd=str(cwd), input=stdin, capture_output=True, text=True, env=env(**extra))


def build(path, answers=ANSWERS, *flags):
    path.mkdir(parents=True, exist_ok=True)
    return run([sys.executable, str(ROOT / "scaffold.py"), "--answers", str(answers), str(path), *flags], ROOT)


def git(repo, *args):
    p = run(["git", *args], repo)
    if p.returncode:
        raise AssertionError(f"git {args}: {p.stderr}")
    return p.stdout.strip()


class Throwaway(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.repo = Path(cls.tmp.name).resolve() / "acme-os"
        p = build(cls.repo)
        if p.returncode:
            raise AssertionError(p.stderr)
        git(cls.repo, "init", "-q")
        git(cls.repo, "symbolic-ref", "HEAD", "refs/heads/main")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-q", "-m", "scaffold")

    def script(self, name, *args, repo=None):
        repo = repo or self.repo
        return run([sys.executable, str(repo / SCRIPTS / f"{name}.py"), *args], repo)


class TestScaffoldedWorkspace(Throwaway):
    def test_its_own_unit_tests_pass(self):
        p = run([sys.executable, "-m", "unittest", "discover", "-s", f"{SCRIPTS}/tests"], self.repo)
        self.assertEqual(0, p.returncode, p.stderr[-4000:])
        self.assertNotIn("skipped", p.stderr)
        self.assertEqual("", git(self.repo, "status", "--porcelain"), "the tests must not touch the workspace")

    def test_digest_has_no_critical_line(self):
        p = self.script("hello_digest", "--no-fetch")
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        self.assertNotIn("CRITICAL", p.stdout + p.stderr)

    def test_health_is_ok_with_the_network_off(self):
        for args in (["--no-network"], []):
            p = self.script("health_check", *args)
            self.assertEqual("OS: OK", p.stdout.strip().split("\n")[-1], p.stdout)
        checks = json.loads(self.script("health_check", "--no-network", "--json").stdout)["checks"]
        self.assertEqual(("off", "off"), (checks["tracker"]["status"], checks["dev-repo"]["status"]))

    def test_drift_reports_nothing(self):
        p = self.script("os_drift", "--ci")
        self.assertEqual(0, p.returncode, p.stdout)
        self.assertIn("config 0, counts 0, retired 0, dead paths 0", p.stdout)

    def test_wiki_lint_reports_nothing(self):
        p = self.script("lint_wiki", "--strict")
        self.assertEqual(0, p.returncode, p.stdout)
        self.assertIn("Findings: 0", p.stdout)

    def test_prose_lint_reports_nothing(self):
        pages = [n for n in git(self.repo, "ls-files", "wiki", "work").split("\n") if n.endswith(".md")]
        p = self.script("prose_lint", *pages)
        self.assertIn("no findings", p.stdout)

    def test_identifier_scan_is_clean(self):
        p = run([sys.executable, str(ROOT / "scan_identifiers.py"), str(self.repo)], ROOT)
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)

    def test_no_placeholder_is_left_anywhere(self):
        for n in git(self.repo, "ls-files").split("\n"):
            self.assertNotIn("{" * 2, (self.repo / n).read_text(encoding="utf-8"), n)

    def test_config_holds_the_answers(self):
        cfg = json.loads((self.repo / scaffold.CONFIG).read_text(encoding="utf-8"))
        self.assertEqual(("Acme Robotics", "Acme PM", "Ada Example"),
                         (cfg["company"]["name"], cfg["company"]["persona"], cfg["founder"]["name"]))
        self.assertIn("Acme Robotics", (self.repo / "README.md").read_text(encoding="utf-8"))

    def test_ignored_files_stay_out_of_git(self):
        self.assertEqual("", git(self.repo, "status", "--porcelain", "--untracked-files=all"))

    def test_keys_are_ignored_and_the_example_is_not(self):
        names = [".env", ".env.local", "app/.env", "key.pem", "credentials.json", ".env.example"]
        p = run(["git", "check-ignore", *names], self.repo)
        self.assertEqual(names[:-1], p.stdout.split())


class TestGuardsFromAnotherFolder(Throwaway):
    """Each guard hook, started the way settings.json starts it, with cwd /tmp."""

    def hook(self, name, tool, tool_input, repo=None):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": "/tmp"}
        p = run([sys.executable, str((repo or self.repo) / f".claude/hooks/{name}.py")], "/tmp", json.dumps(payload))
        self.assertEqual((0, ""), (p.returncode, p.stderr))
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] if p.stdout.strip() else "allow"

    def test_raw_and_placement(self):
        self.assertEqual("deny", self.hook("raw_immutable_guard", "Write", {"file_path": f"{self.repo}/raw/meetings/a.md"}))
        self.assertEqual("deny", self.hook("work_guard", "Write", {"file_path": f"{self.repo}/work/sales/a.md", "content": "x"}))

    def test_subagent_scope(self):
        state = self.repo / ".claude/state/subagent_active.json"
        state.write_text(json.dumps({"skill": "hello", "authorized_writes": ["wiki/states/*.md"]}))
        self.addCleanup(state.unlink)
        self.assertEqual("deny", self.hook("subagent_scope_guard", "Edit", {"file_path": f"{self.repo}/wiki/index.md"}))
        self.assertEqual("deny", self.hook("subagent_scope_guard", "mcp__any__create_issue", {}))
        self.assertEqual("allow", self.hook("subagent_scope_guard", "Edit", {"file_path": f"{self.repo}/wiki/states/a.md"}))

    def test_dev_repo_and_protected_people(self):
        with tempfile.TemporaryDirectory() as d:
            answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
            answers.update(dev_repo={"repo": "acme-robotics/acme-app", "branch": "main", "authors": []},
                           protected_people=[{"name": "Grace Sample", "tokens": ["grace"]}])
            f, repo = Path(d) / "answers.json", Path(d).resolve() / "os"
            f.write_text(json.dumps(answers))
            self.assertEqual(0, build(repo, f).returncode)
            dev = repo.parent / "acme-app"
            self.assertEqual("deny", self.hook("dev_repo_file_guard", "Write", {"file_path": f"{dev}/a.py"}, repo))
            self.assertEqual("deny", self.hook("dev_repo_bash_guard", "Bash", {"command": f"git -C {dev} push"}, repo))
            self.assertEqual("allow", self.hook("dev_repo_bash_guard", "Bash", {"command": f"git -C {dev} log"}, repo))
            memo = {"file_path": f"{repo}/work/relations/deliverables/grace-memo.md"}
            self.assertEqual("ask", self.hook("work_guard", "Write", memo, repo))
            self.assertIn("\n/acme-app/\n", (repo / ".gitignore").read_text(encoding="utf-8"))


class TestRitualLoop(Throwaway):
    """One day in a new workspace, from /hello to the /goodbye fold-in."""

    def digest(self):
        p = self.script("hello_digest", "--no-fetch", "--json")
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_hello_register_goodbye(self):
        repo, doc = self.repo, "work/sales/deliverables/pilot-terms.md"
        # /hello Step 0
        self.assertIn("TRACKER: ok", self.script("tracker", "view", "--write").stdout)
        self.assertEqual([], self.digest()["tasks"]["active"])
        self.assertEqual("OS: OK", self.script("health_check").stdout.strip().split("\n")[-1])

        # /register on a new deliverable creates an in-house task
        (repo / doc).write_text("# Pilot terms\n\nDraft terms for the first customers.\n", encoding="utf-8")
        p = self.script("register_pointer", doc, "--title", "Pilot terms", "--intent", "draft terms for the first customers")
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        pointer = (repo / "wiki/pointers/pilot-terms-status.md").read_text(encoding="utf-8")
        tid = re.search(r"^task_id: (SALES-new-\w{6})$", pointer, re.M).group(1)
        self.assertTrue((repo / f"tasks/{tid}.md").exists())
        self.assertIn(tid, self.script("tracker", "find", "--key", "doc:pilot-terms").stdout)

        # the deliverable's task gate, then the next /hello sees the task
        self.assertIn(f"TRACKER: ok {tid}", self.script("tracker", "set-due", tid, "2030-01-31").stdout)
        self.script("tracker", "view", "--write")
        self.assertEqual([tid], [t["id"] for t in self.digest()["tasks"]["active"]])
        self.assertEqual("OS: OK", self.script("health_check").stdout.strip().split("\n")[-1])
        self.assertIn("Findings: 0", self.script("lint_wiki", "--strict").stdout)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "register pilot terms")

        # another chat pushed its branch; the dry run lists it and merges nothing
        origin = repo.parent / "origin.git"
        git(repo, "init", "-q", "--bare", str(origin))
        git(repo, "remote", "add", "origin", str(origin))
        git(repo, "push", "-q", "origin", "main")
        git(repo, "checkout", "-q", "-b", "claude/other-chat")
        self.script("tracker", "create", "--title", "Call five customers", "--prefix", "SALES")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "plan customer calls")
        git(repo, "push", "-q", "origin", "claude/other-chat")
        git(repo, "checkout", "-q", "-b", "claude/closing-chat", "main")
        git(repo, "branch", "-q", "-D", "claude/other-chat")
        head = git(repo, "rev-parse", "HEAD")
        p = self.script("goodbye_collect", "--dry-run")
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        self.assertIn("claude/other-chat", p.stdout)
        self.assertEqual((head, ""), (git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain")))

        # the real close folds it in and numbers every task, mentions included
        p = self.script("goodbye_collect", "--merge")
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        self.assertEqual(0, self.script("tasks", "assign").returncode)
        self.script("tracker", "view", "--write")
        self.assertEqual(0, self.script("tasks", "check", "--final").returncode)
        self.assertEqual({"SALES-001.md", "SALES-002.md", "README.md"}, {x.name for x in (repo / "tasks").iterdir()})
        self.assertNotIn("-new-", (repo / "wiki/pointers/pilot-terms-status.md").read_text(encoding="utf-8"))
        self.assertIn("Findings: 0", self.script("lint_wiki", "--strict").stdout)


class TestTasksAcrossBranches(Throwaway):
    def ci_task_step(self, repo, ref):
        """Run the task step of the shipped workflow, exactly as written there."""
        wf = (repo / ".github/workflows/checks.yml").read_text(encoding="utf-8")
        block = re.search(r"- name: Task IDs.*?run: \|\n(.*?)(?=\n\n|\Z)", wf, re.S).group(1)
        body = "\n".join(l[10:] for l in block.split("\n"))
        return run(["bash", "-e", "-c", body], repo, GITHUB_REF=ref)

    def test_fold_assign_and_ci(self):
        repo = self.repo
        for chat in ("a", "b"):
            git(repo, "checkout", "-q", "-b", f"claude/{chat}", "main")
            p = self.script("tracker", "create", "--title", f"Task of chat {chat}", "--prefix", "OPS")
            self.assertEqual(0, p.returncode, p.stderr)
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", f"chat {chat}")
        git(repo, "checkout", "-q", "main")
        for chat in ("a", "b"):
            git(repo, "merge", "-q", "--no-edit", f"claude/{chat}")
        self.assertEqual(0, self.ci_task_step(repo, "refs/heads/claude/a").returncode, "temporary IDs are fine on a chat branch")
        self.assertNotEqual(0, self.ci_task_step(repo, "refs/heads/main").returncode, "but not on main")
        p = self.script("tasks", "assign")
        self.assertEqual(0, p.returncode, p.stderr)
        self.assertEqual({"OPS-001.md", "OPS-002.md", "README.md"}, {x.name for x in (repo / "tasks").iterdir()})
        self.assertEqual(0, self.ci_task_step(repo, "refs/heads/main").returncode)
        shutil.copy(repo / "tasks/OPS-001.md", repo / "tasks/OPS-0001.md")
        for ref in ("refs/heads/main", "refs/heads/claude/a", "refs/pull/1/merge"):
            p = self.ci_task_step(repo, ref)
            self.assertNotEqual(0, p.returncode, "CI must fail on a duplicate ID")
            self.assertIn("duplicate task ID", p.stdout + p.stderr)


class TestScaffoldRefusals(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        self.answers = json.loads(ANSWERS.read_text(encoding="utf-8"))

    def refuse(self, want, answers=None, **kw):
        target = self.dir / "t"
        target.mkdir(exist_ok=True)
        before = sorted(target.rglob("*"))
        with self.assertRaises(scaffold.ScaffoldError) as cm:
            scaffold.scaffold(self.answers if answers is None else answers, target, **kw)
        self.assertIn(want, str(cm.exception))
        self.assertEqual(before, sorted(target.rglob("*")), "a refused run writes nothing")

    def test_bad_answers(self):
        self.refuse("company.name", {**self.answers, "company": {"name": " "}})
        self.refuse("founder.name", {"company": {"name": "Acme"}})
        self.refuse("timezone", {**self.answers, "timezone": "Nowhere"})
        self.refuse("unknown key tracker.bakend", {**self.answers, "tracker": {"bakend": "inhouse"}})

    def test_existing_files(self):
        target = self.dir / "t"
        target.mkdir()
        (target / "README.md").write_text("mine\n")
        self.refuse("README.md")
        written, kept = scaffold.scaffold(self.answers, target, keep_existing=True)
        self.assertEqual(["README.md"], kept)
        self.assertEqual("mine\n", (target / "README.md").read_text())
        self.assertEqual(scaffold.CONFIG, written[0], "the config is written before anything else")

    def test_an_existing_os_file_is_never_kept(self):
        target = self.dir / "t"
        (target / ".claude").mkdir(parents=True)
        (target / ".claude/settings.json").write_text("{}")
        self.refuse(".claude/settings.json", keep_existing=True)

    def test_target_inside_this_repo(self):
        with self.assertRaises(scaffold.ScaffoldError):
            scaffold.scaffold(self.answers, ROOT / "tests")


if __name__ == "__main__":
    unittest.main()
