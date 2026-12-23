"""Tests for prose_lint + the prose_check hook, health_check, os_drift, register_pointer,
session_telemetry, the heartbeat hook and the checks workflow.

Run: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import os_fixture as F

ROOT = Path(__file__).resolve().parents[4]
SCRIPTS = ROOT / ".claude/state/scripts"
HOOKS = ROOT / ".claude/hooks"


def load(path, repo=None):
    mod = F.load(path.stem, repo or ROOT)
    if repo is not None:
        mod.REPO = Path(repo)
    return mod


def page(ptype, tldr_words=10, body_words=10, extra=""):
    tldr = " ".join(["word"] * tldr_words)
    body = " ".join(["body"] * body_words)
    return (f"---\ntitle: T\ntype: {ptype}\n---\n\n# T\n\n## TL;DR\n\n{tldr}\n\n## Finding\n\n{body}\n{extra}\n"
            f"## Connections\n\n- x\n\n## Sources\n\n- y\n")


class TestProseLint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = load(SCRIPTS / "prose_lint.py")

    def checks(self, relpath, text, **kw):
        return [c for c, _m in self.L.lint_text(relpath, text, **kw)]

    def test_tldr_budget_with_stretch(self):
        self.assertNotIn("tldr", self.checks("wiki/concepts/x.md", page("concept", tldr_words=44)))  # 44 <= 40*1.1
        self.assertIn("tldr", self.checks("wiki/concepts/x.md", page("concept", tldr_words=45)))

    def test_signal_and_decision_body(self):
        self.assertIn("body", self.checks("wiki/signals/x.md", page("signal", body_words=500)))
        self.assertNotIn("body", self.checks("wiki/signals/x.md", page("signal", body_words=300)))
        self.assertNotIn("body", self.checks("wiki/decisions/x.md", page("decision", body_words=800)))
        self.assertIn("body", self.checks("wiki/decisions/x.md", page("decision", body_words=900)))

    def test_state_current_section(self):
        txt = "---\ntype: state\n---\n# S\n\n## Current state\n\n" + " ".join(["w"] * 400) + "\n\n## Freshness\n\nok\n"
        self.assertIn("current", self.checks("wiki/states/s.md", txt))

    def test_index_entries_only_selected_lines(self):
        long = "- [A](a.md) — " + " ".join(["w"] * 40)
        txt = "# Index\n\n" + long + "\n- [B](b.md) — short entry\n"
        self.assertIn("index", self.checks("wiki/index.md", txt))
        self.assertEqual([], self.checks("wiki/index.md", txt, index_lines={4}))

    def test_log_newest_entry_only(self):
        txt = ("# Log\n\n## [2031-11-11] edit | new\n\n" + " ".join(["w"] * 30) +
               "\n\n## [2031-11-10] edit | old\n\n" + " ".join(["w"] * 300) + "\n")
        self.assertEqual([], self.checks("wiki/log.md", txt))
        txt2 = "# Log\n\n## [2031-11-11] edit | new\n\n" + " ".join(["w"] * 90) + "\n"
        self.assertIn("log", self.checks("wiki/log.md", txt2))

    def test_deliverable_budget_appendix_and_summary(self):
        body = "# D\n\n## TL;DR\n\nshort\n\n" + " ".join(["w"] * 1400) + "\n\n## Appendix\n\n" + " ".join(["w"] * 3000)
        self.assertNotIn("deliverable", self.checks("work/sales/deliverables/d.md", body))
        nosum = "# D\n\nIntro para.\n\n" + " ".join(["w"] * 20)
        self.assertIn("deliverable", self.checks("work/sales/deliverables/d.md", nosum))
        self.assertEqual([], self.checks("work/sales/deliverables/done/d.md", nosum))

    def test_banned_allowlist_quotes_code(self):
        self.assertIn("banned", self.checks("wiki/concepts/x.md", page("concept", extra="We leverage AI.\n")))
        for ok in ('He said "a seamless flow".\n', "Run `robust` flag.\n", "| seamless | table |\n"):
            self.assertNotIn("banned", self.checks("wiki/concepts/x.md", page("concept", extra=ok)), ok)

    def test_filler_and_enum(self):
        self.assertIn("filler", self.checks("wiki/concepts/x.md", page("concept", extra="It's important to note the gap.\n")))
        self.assertIn("enum", self.checks("wiki/concepts/x.md", page("concept", extra="We need (1) a key and (2) a host.\n")))
        self.assertNotIn("enum", self.checks("wiki/concepts/x.md", page("concept", extra="1. a key\n2. a host\n")))
        self.assertIn("enum", self.checks("wiki/concepts/x.md", page("concept", extra="First, save the key. Second, add the host.\n")))
        self.assertNotIn("enum", self.checks("wiki/concepts/x.md", page("concept", extra="The first customer came in the second week.\n")))
        self.assertNotIn("enum", self.checks("wiki/concepts/x.md", page("concept", extra="Meeting #1 framed it; Meeting #2 measured it; both count.\n")))

    def test_connector_synthesis_only(self):
        extra = "The plan works — the team agrees.\n"
        self.assertIn("connector", self.checks("wiki/synthesis/x.md", page("synthesis", extra=extra)))
        self.assertNotIn("connector", self.checks("wiki/concepts/x.md", page("concept", extra=extra)))

    def test_retired_status_field(self):
        txt = "---\ntype: concept\nstatus: draft\n---\n# C\n\n## TL;DR\n\nok\n"
        self.assertIn("status", self.checks("wiki/concepts/x.md", txt))
        self.assertNotIn("status", self.checks("work/sales/reference/x.md", txt))

    def test_skips_and_exit_zero(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            (repo / "work/research").mkdir(parents=True)
            (repo / "work/research/r.md").write_text(page("concept", tldr_words=300))
            L = load(SCRIPTS / "prose_lint.py", repo)
            self.assertEqual([], L.lint_file(repo / "work/research/r.md")[1])
            self.assertEqual(0, L.main([str(repo / "work/research/r.md")]))


class TestProseCheckHook(unittest.TestCase):
    def run_hook(self, payload, root):
        p = F.run_hook(root, "prose_check", payload, cwd="/tmp")
        return p.returncode, p.stdout.decode()

    def fixture(self):
        d = tempfile.TemporaryDirectory()
        root = F.workspace(d.name)
        (root / "wiki/signals").mkdir(parents=True)
        return d, root

    def test_warns_on_over_budget_and_silent_when_clean(self):
        d, root = self.fixture()
        with d:
            f = root / "wiki/signals/s.md"
            f.write_text(page("signal", tldr_words=90))
            rc, out = self.run_hook({"tool_name": "Write", "tool_input": {"file_path": str(f)}}, root)
            self.assertEqual(0, rc)
            self.assertIn("TL;DR", json.loads(out)["hookSpecificOutput"]["additionalContext"])
            f.write_text(page("signal"))
            rc, out = self.run_hook({"tool_name": "Edit", "tool_input": {"file_path": str(f)}}, root)
            self.assertEqual((0, ""), (rc, out))

    def test_ignores_non_md_outside_and_bad_input(self):
        d, root = self.fixture()
        with d:
            (root / "x.py").write_text("x")
            for payload in ({"tool_name": "Write", "tool_input": {"file_path": str(root / "x.py")}},
                            {"tool_name": "Read", "tool_input": {"file_path": str(root / "wiki/signals/s.md")}},
                            b"not json"):
                rc, out = self.run_hook(payload, root)
                self.assertEqual((0, ""), (rc, out))



class TestHealthCheck(unittest.TestCase):
    def fixture(self, hooks_ok=True, model="opus"):
        d = tempfile.TemporaryDirectory()
        r = Path(d.name)
        F.write_config(r, dev_repo=None)
        (r / ".claude/hooks").mkdir(parents=True)
        (r / ".claude/agents").mkdir(parents=True)
        (r / ".claude/hooks/good.py").write_text("x = 1\n")
        if not hooks_ok:
            (r / ".claude/hooks/bad.py").write_text("def (:\n")
        cmds = ['python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/good.py"']
        if not hooks_ok:
            cmds += ['python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/bad.py"',
                     'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/missing.py"']
        (r / ".claude/settings.json").write_text(json.dumps(
            {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": c} for c in cmds]}]}}))
        (r / ".claude/agents/a.md").write_text(f"---\nname: a\nmodel: {model}\neffort: high\n---\nbody\n")
        return d, load(SCRIPTS / "health_check.py", r)

    def test_all_good_offline(self):
        d, H = self.fixture()
        with d:
            res = H.collect(network=False)
            self.assertEqual("ok", res["hooks"][0])
            self.assertEqual("ok", res["agents"][0])
            self.assertEqual("ok", res["config"][0])
            for off in ("tracker", "dev-repo", "ceremony", "router"):
                self.assertEqual("off", res[off][0], (off, res[off]))

    def test_broken_hooks_and_model_degrade(self):
        d, H = self.fixture(hooks_ok=False, model="other-model-4")
        with d:
            res = H.collect(network=False)
            self.assertEqual("fail", res["hooks"][0])
            self.assertIn("missing.py missing", res["hooks"][1])
            self.assertIn("bad.py does not compile", res["hooks"][1])
            self.assertEqual("fail", res["agents"][0])
            v = H.verdict(res)
            self.assertTrue(v.startswith("OS: DEGRADED"))
            self.assertIn("hooks", v)
            self.assertIn("agents", v)

    def test_missing_config_is_red(self):
        d, H = self.fixture()
        with d:
            (H.REPO / ".claude/os.config.json").unlink()
            res = load(SCRIPTS / "health_check.py", H.REPO).collect(network=False)
            self.assertEqual("fail", res["config"][0])

    def test_calendar_on_without_an_id_is_red(self):
        d, H = self.fixture()
        with d:
            F.write_config(H.REPO, dev_repo=None, ceremony={"calendar": True})
            self.assertEqual("fail", H.check_ceremony()[0])

    def test_duplicate_task_id_is_red(self):
        d, H = self.fixture()
        with d:
            (H.REPO / "tasks").mkdir()
            for n in ("PM-001", "PM-1"):
                (H.REPO / f"tasks/{n}.md").write_text("---\nid: PM-001\ntitle: \"T\"\nstatus: todo\nowner: \"\"\ndue:\n"
                                                      "priority: medium\nprefix: PM\nlinks: []\ncreated: 2031-01-01\n"
                                                      "updated: 2031-01-01\n---\n\nx\n")
            self.assertEqual("fail", H.check_tracker()[0])

    def test_main_never_raises(self):
        d, H = self.fixture()
        with d:
            self.assertEqual(0, H.main(["--no-network", "--json"]))


class TestOsDrift(unittest.TestCase):
    def fixture(self, model="opus"):
        d = tempfile.TemporaryDirectory()
        r = Path(d.name)
        (r / ".claude/agents").mkdir(parents=True)
        (r / ".claude/hooks").mkdir(parents=True)
        (r / "wiki/states").mkdir(parents=True)
        (r / "wiki/decisions").mkdir(parents=True)
        (r / "wiki/decisions/real.md").write_text("x")
        for n in ("a", "b"):
            (r / f".claude/agents/{n}.md").write_text(f"---\nmodel: {model}\n---\n")
        (r / ".claude/hooks/h.py").write_text("x = 1\n")
        (r / ".claude/settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/h.py"'}]}]}}))
        (r / "CLAUDE.md").write_text(
            "We run 2 specialists and 1 hook scripts.\n"
            "Old note: 5 specialists (history, retired 2031-06-01).\n"
            "See `wiki/decisions/real.md` and `wiki/decisions/gone.md` and `wiki/decisions/<slug>.md`.\n"
            "Hooks are in settings.local.json here.\n")
        (r / "AGENTS.md").write_text("Roster: 3 specialists.\n")
        return d, load(SCRIPTS / "os_drift.py", r)

    def test_counts_paths_retired(self):
        d, D = self.fixture()
        with d:
            res = D.collect()
            self.assertEqual([], res["config"])
            self.assertEqual(1, len(res["counts"]))
            self.assertIn("AGENTS.md:1 says 3 specialists", res["counts"][0])
            self.assertEqual(["CLAUDE.md: dead path wiki/decisions/gone.md"], res["paths"])
            self.assertTrue(any("settings" in x for x in res["retired"]))
            self.assertEqual(0, D.main(["--ci"]))

    def test_a_local_agent_keeps_the_stated_count_right(self):
        mod = load(SCRIPTS / "os_drift.py")
        with tempfile.TemporaryDirectory() as d:
            mod.REPO = Path(d)
            (mod.REPO / ".claude/agents").mkdir(parents=True)
            for name in ("a", "b", "local-c"):
                (mod.REPO / f".claude/agents/{name}.md").write_text("x")
            self.assertEqual({2, 3}, mod.reality()["specialists"])

    def test_exclude_takes_plain_paths_only(self):
        check = load(SCRIPTS / "os_config.py").exclude_problem
        self.assertIsNone(check([]))
        self.assertIsNone(check([".claude/skills/kill/", "os/design-notes.md"]))
        for bad in (None, "os", [1], ["/"], ["/x"], ["../x"], ["a/../b"], ["os/*"]):
            self.assertTrue(check(bad), bad)

    def test_ci_fails_only_on_config(self):
        d, D = self.fixture(model="other-model-4")
        with d:
            self.assertTrue(D.collect()["config"])
            self.assertEqual(1, D.main(["--ci"]))
            self.assertEqual(0, D.main([]))


class TestDriftLocalTerms(unittest.TestCase):
    def test_local_retired_terms_are_found_in_overviews_and_sales_docs(self):
        # A retired price is the usual case: it lives on in an overview or a partner guide.
        d, D = TestOsDrift().fixture()
        with d:
            r = D.REPO
            (r / "wiki/overviews").mkdir(parents=True)
            (r / "work/sales/reference").mkdir(parents=True)
            (r / "wiki/overviews/sales.md").write_text("Starter plan $19/mo is the list price.\n")
            (r / "work/sales/reference/guide.md").write_text("1 seat at $19/mo\nOld $19/mo, superseded.\n")
            cfg = json.loads((SCRIPTS / "drift_terms.json").read_text(encoding="utf-8"))
            cfg["live_docs"].append("work/sales/reference/*.md")
            cfg["retired"].append({"term": r"\$19/mo", "why": "retired price"})
            D.HISTORY = [w.lower() for w in cfg.get("history_words", [])]
            files = [p for p in D.live_docs(cfg) if p.exists()]
            found = D.check_retired(files, cfg)
            self.assertTrue(any("wiki/overviews/sales.md:1" in x for x in found), found)
            self.assertTrue(any("work/sales/reference/guide.md:1" in x for x in found), found)
            self.assertFalse(any("guide.md:2" in x for x in found), found)


class TestRegisterPointer(unittest.TestCase):
    def fixture(self):
        d = tempfile.TemporaryDirectory()
        r = Path(d.name)
        (r / "work/sales/deliverables").mkdir(parents=True)
        (r / "work/research").mkdir(parents=True)
        (r / "wiki/pointers").mkdir(parents=True)
        (r / "work/sales/deliverables/2031-11-12-pilot-terms.md").write_text("# Pilot terms\n")
        (r / "work/research/notes.md").write_text("x")
        (r / "wiki/index.md").write_text("# Index\n\n## Synthesis (1)\n\n### Product (1)\n\n- [a](pointers/a-status.md) — x\n\n"
                                         "### Sales — GTM (2)\n\n- [b](pointers/b-status.md) — y\n- [c](pointers/c-status.md) — z\n\n"
                                         "## How to read this index\n\nok\n")
        (r / "wiki/log.md").write_text("# Log\n\nHeader.\n\n## [2031-11-11] edit | old\n\n- x\n")
        return d, load(SCRIPTS / "register_pointer.py", r)

    def test_writes_pointer_index_log_and_is_idempotent(self):
        d, R = self.fixture()
        with d:
            args = ["work/sales/deliverables/2031-11-12-pilot-terms.md", "--title", "Pilot terms",
                    "--intent", "Draft pilot terms for the first customer cohort", "--no-task"]
            self.assertEqual(0, R.main(args))
            ptr = (R.REPO / "wiki/pointers/pilot-terms-status.md").read_text()
            self.assertIn("artifact_status: in-progress", ptr)
            self.assertIn("artifact_path: work/sales/deliverables/2031-11-12-pilot-terms.md", ptr)
            self.assertNotIn("task_id", ptr)
            idx = (R.REPO / "wiki/index.md").read_text()
            self.assertIn("### Sales — GTM (3)", idx)
            self.assertLess(idx.index("pilot-terms-status"), idx.index("## How to read"))
            self.assertGreater(idx.index("pilot-terms-status"), idx.index("c-status"))
            log = (R.REPO / "wiki/log.md").read_text()
            self.assertLess(log.index("register | work/sales"), log.index("[2031-11-11]"))
            before = (idx, log)
            self.assertEqual(0, R.main(args))
            self.assertEqual(before, ((R.REPO / "wiki/index.md").read_text(), (R.REPO / "wiki/log.md").read_text()))

    def test_refusals_and_new_domain_heading(self):
        d, R = self.fixture()
        with d:
            self.assertEqual(2, R.main(["work/research/notes.md", "--title", "t", "--intent", "i", "--no-task"]))
            self.assertEqual(2, R.main(["wiki/index.md", "--title", "t", "--intent", "i", "--no-task"]))
            self.assertEqual(2, R.main(["work/sales/deliverables/missing.md", "--title", "t", "--intent", "i", "--no-task"]))
            (R.REPO / "work/finance/reference").mkdir(parents=True)
            (R.REPO / "work/finance/reference/runway.md").write_text("x")
            self.assertEqual(0, R.main(["work/finance/reference/runway.md", "--title", "Runway", "--intent", "Track runway", "--no-task"]))
            self.assertIn("### Finance (1)", (R.REPO / "wiki/index.md").read_text())

    def test_first_entry_of_an_empty_section_keeps_the_blank_line(self):
        d, R = self.fixture()
        with d:
            text = R.add_index_entry("## Synthesis (0)\n\n### Sales (0)\n\n## How to read\n", "sales", "- x")
            self.assertEqual("## Synthesis (0)\n\n### Sales (1)\n\n- x\n\n## How to read\n", text)


class TestRegisterPointerIndexAndYaml(unittest.TestCase):
    """New entries stay out of the Retired list; a colon in the title stays valid YAML."""

    def fixture(self):
        d = tempfile.TemporaryDirectory()
        r = Path(d.name)
        (r / "work/sales/deliverables").mkdir(parents=True)
        (r / "wiki/pointers").mkdir(parents=True)
        (r / "work/sales/deliverables/2031-11-12-pilot-terms.md").write_text("# Pilot terms\n")
        (r / "wiki/index.md").write_text(
            "# Index\n\n## Synthesis (1)\n\n### Sales — GTM (3)\n\n- [b](pointers/b-status.md) — y\n"
            "- [c](pointers/c-status.md) — z\n\n**Retired (1)**:\n- [old](pointers/old-status.md) — consumed 2031-09-08\n\n"
            "## How to read this index\n\nok\n")
        (r / "wiki/log.md").write_text("# Log\n\n## [2031-11-11] edit | old\n")
        return d, load(SCRIPTS / "register_pointer.py", r)

    def test_new_entry_goes_above_retired_list_and_title_is_valid_yaml(self):
        d, R = self.fixture()
        with d:
            args = ["work/sales/deliverables/2031-11-12-pilot-terms.md", "--title", "Sprint 2: pilot terms",
                    "--intent", "Draft pilot terms", "--no-task"]
            self.assertEqual(0, R.main(args))
            idx = (R.REPO / "wiki/index.md").read_text()
            self.assertGreater(idx.index("pilot-terms-status"), idx.index("c-status"))
            self.assertLess(idx.index("pilot-terms-status"), idx.index("**Retired"))
            ptr = (R.REPO / "wiki/pointers/pilot-terms-status.md").read_text()
            title = next(l for l in ptr.splitlines() if l.startswith("title: "))
            self.assertEqual(json.loads(title[len("title: "):]), "Sprint 2: pilot terms — status")


class TestChecksWorkflow(unittest.TestCase):
    def test_wiki_lint_step_is_strict_and_reachable(self):
        # Without --strict lint_wiki always exits 0, so a HIGH finding would never fail the build.
        wf = (ROOT / ".github/workflows/checks.yml").read_text()
        self.assertIn("lint_wiki.py --strict", wf)
        self.assertIn("|| rc=$?", wf)
        self.assertNotIn("lint_wiki.py ||", wf)
        self.assertIn("exit $rc", wf)


class TestHooksLive(unittest.TestCase):
    """health_check hooks-live: did this repo's settings.json hooks load in THIS session?"""
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.r = Path(self.d.name)
        (self.r / ".claude/state/jev-router/log").mkdir(parents=True)
        self.H = load(SCRIPTS / "health_check.py", self.r)
        self.H.claude_cwd = lambda: self.r
        self.H.claude_started = lambda: None
        self.env = unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "sess-1"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.d.cleanup()

    def beat(self, ts):
        (self.r / ".claude/state/hooks_heartbeat.json").write_text(
            json.dumps({"sessions": {"sess-1": {"ts": ts, "source": "resume", "cwd": str(self.r)}}}))

    def test_outside_claude_code_is_off(self):
        with unittest.mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": ""}):
            self.assertEqual("off", self.H.check_hooks_live()[0])

    def test_running_outside_repo_fails_even_with_old_evidence(self):
        self.beat("2031-11-11T20:29:30+0000")
        (self.r / ".claude/state/jev-router/log/2031-11-11_sess-1.jsonl").write_text('{"event":"pre"}\n')
        self.H.claude_cwd = lambda: self.r.parent
        st, detail = self.H.check_hooks_live()
        self.assertEqual("fail", st)
        self.assertIn("Start a new session", detail)
        res = {n: ("ok", "") for n in self.H.ORDER}
        res["hooks-live"] = (st, detail)
        self.assertEqual("OS: DEGRADED (hooks-live)", self.H.verdict(res))

    def test_fresh_heartbeat_is_ok_and_stale_one_is_not(self):
        import time as _t
        now = _t.time()
        self.H.claude_started = lambda: now - 60
        self.beat(_t.strftime("%Y-%m-%dT%H:%M:%S+0000", _t.gmtime(now - 30)))
        self.assertEqual("ok", self.H.check_hooks_live()[0])
        self.beat(_t.strftime("%Y-%m-%dT%H:%M:%S+0000", _t.gmtime(now - 3600)))
        self.assertEqual("warn", self.H.check_hooks_live()[0])

    def test_router_rows_count_when_start_time_unknown(self):
        self.H.claude_cwd = lambda: None
        self.assertEqual("warn", self.H.check_hooks_live()[0])
        (self.r / ".claude/state/jev-router/log/2031-11-12_sess-1.jsonl").write_text('{"event":"pre"}\n')
        self.assertEqual(("ok", "loaded this session (router log rows)"), self.H.check_hooks_live())

    def test_two_repo_start_dir_counts_only_with_pinned_hooks(self):
        # A two-repo cloud session starts above the clones; the environment setup script can
        # copy this repo's hooks there with absolute paths.
        base = self.r / "base"
        repo = base / "acme-os"
        (repo / ".claude/state/jev-router/log").mkdir(parents=True)
        H = load(SCRIPTS / "health_check.py", repo)
        H.claude_cwd = lambda: base
        H.claude_started = lambda: None
        st, detail = H.check_hooks_live()
        self.assertEqual("fail", st)
        self.assertIn(f"{base}/.claude/settings.json", detail)
        (base / ".claude").mkdir()
        cmd = f'CLAUDE_PROJECT_DIR="{repo}" python3 "{repo}/.claude/hooks/raw_immutable_guard.py"'
        (base / ".claude/settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"command": cmd}]}]}}))
        self.assertEqual("warn", H.check_hooks_live()[0])
        (repo / ".claude/state/jev-router/log/2031-11-13_sess-1.jsonl").write_text('{"event":"pre"}\n')
        self.assertEqual("ok", H.check_hooks_live()[0])
        H.claude_cwd = lambda: self.r
        self.assertEqual("fail", H.check_hooks_live()[0], "only the folder directly above acme-os counts")

    def test_subfolder_of_repo_is_not_a_fail(self):
        self.H.claude_cwd = lambda: self.r / "wiki"
        self.assertEqual("warn", self.H.check_hooks_live()[0])


class TestHeartbeatHook(unittest.TestCase):
    def run_hook(self, repo, stdin):
        p = F.run_hook(repo, "worktree_guard", stdin, cwd="/tmp")
        self.assertEqual(0, p.returncode)
        return p.stdout.decode()

    def test_writes_heartbeat_keeps_20_and_stays_silent(self):
        with tempfile.TemporaryDirectory() as d:
            r = F.workspace(d)
            self.assertEqual("", self.run_hook(r, json.dumps({"session_id": "abc", "source": "resume"})))
            beat = json.loads((r / ".claude/state/hooks_heartbeat.json").read_text())["sessions"]
            self.assertEqual("resume", beat["abc"]["source"])
            for i in range(25):
                self.run_hook(r, json.dumps({"session_id": f"s{i:02d}"}))
            self.assertEqual(20, len(json.loads((r / ".claude/state/hooks_heartbeat.json").read_text())["sessions"]))
            self.assertEqual("", self.run_hook(r, "{not json"))
            self.assertEqual([], list((r / ".claude/state").glob("*.tmp")))


class TestSessionTelemetry(unittest.TestCase):
    def test_summarize_dedupes_and_counts(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d)
            (r / ".claude/state/jev-router/log").mkdir(parents=True)
            (r / ".claude/state/jev-router/log/2031-11-12_s1.jsonl").write_text(
                json.dumps({"event": "post", "total_tokens": 500, "result_words": 120, "resolved_model": "claude-sonnet-5-5"}) + "\n")
            u = {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 7}
            rows = [
                {"type": "user", "timestamp": "2031-11-12T10:00:00Z", "sessionId": "s1"},
                {"type": "assistant", "timestamp": "2031-11-12T10:01:00Z", "sessionId": "s1",
                 "message": {"id": "m1", "model": "claude-opus-5-5", "usage": u, "content": [{"type": "text", "text": "one two three"}]}},
                {"type": "assistant", "timestamp": "2031-11-12T10:01:01Z", "sessionId": "s1",
                 "message": {"id": "m1", "model": "claude-opus-5-5", "usage": u,
                             "content": [{"type": "tool_use", "name": "Agent", "input": {}}]}},
                {"type": "assistant", "timestamp": "2031-11-12T10:31:00Z", "sessionId": "s1",
                 "message": {"id": "m2", "model": "claude-opus-5-5", "usage": u, "content": [{"type": "text", "text": "a b c d e f g"}]}},
                {"type": "assistant", "isSidechain": True, "timestamp": "2031-11-12T10:32:00Z",
                 "message": {"id": "x", "model": "claude-sonnet-5-5", "usage": u, "content": [{"type": "text", "text": "side"}]}},
            ]
            t = r / "t.jsonl"
            t.write_text("\n".join(json.dumps(x) for x in rows) + "\nnot json\n")
            T = load(SCRIPTS / "session_telemetry.py", r)
            s = T.summarize(t)
            self.assertEqual(32, s["duration_min"])  # sidechain time counts toward session length
            self.assertEqual({"claude-opus-5-5": {"input": 20, "output": 10, "cache_read": 200, "cache_write": 14}}, s["tokens"])
            self.assertEqual(2, s["assistant_turns"])
            self.assertEqual(5, s["assistant_words_median"])
            self.assertEqual(1, s["subagent_launches"])
            self.assertEqual(500, s["subagent_tokens"])
            self.assertIn("telemetry:", T.to_yaml(s))
            self.assertEqual(0, T.main(["--transcript", str(r / "missing.jsonl"), "--yaml"]))

    def test_split_session_reads_every_transcript_file(self):
        # A cloud session resumed from another folder writes a second file under a second project slug.
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            u = {"input_tokens": 1, "output_tokens": 1}
            for slug, ts, mid in (("-work-acme-os", "2031-11-11T20:00:00Z", "m1"), ("-work", "2031-11-12T20:00:00Z", "m2")):
                f = home / ".claude/projects" / slug / "sid-9.jsonl"
                f.parent.mkdir(parents=True)
                f.write_text(json.dumps({"type": "assistant", "timestamp": ts, "sessionId": "sid-9",
                                         "message": {"id": mid, "model": "claude-opus-5-5", "usage": u,
                                                     "content": [{"type": "tool_use", "id": "tu1", "name": "Agent"}]}}) + "\n")
            with unittest.mock.patch.dict(os.environ, {"HOME": str(home), "CLAUDE_CODE_SESSION_ID": "sid-9"}):
                T = load(SCRIPTS / "session_telemetry.py", home)
                files = T.default_transcripts()
                self.assertEqual(2, len(files))
                s = T.summarize(files)
            self.assertEqual(1440, s["duration_min"])
            self.assertEqual(1, s["subagent_launches"])  # same tool call id in both files counts once

    def test_record_copied_into_both_files_counts_once(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d)
            rec = {"type": "assistant", "uuid": "u1", "timestamp": "2031-11-12T10:00:00Z", "sessionId": "s",
                   "message": {"id": "m1", "model": "claude-opus-5-5", "usage": {"output_tokens": 3},
                               "content": [{"type": "text", "text": "one two three"}]}}
            later = dict(rec, uuid="u2", timestamp="2031-11-12T10:10:00Z",
                         message=dict(rec["message"], id="m2", content=[{"type": "text", "text": "four five"}]))
            (r / "a.jsonl").write_text(json.dumps(rec) + "\n")
            (r / "b.jsonl").write_text(json.dumps(rec) + "\n" + json.dumps(later) + "\n")
            T = load(SCRIPTS / "session_telemetry.py", r)
            out = T.summarize([r / "a.jsonl", r / "b.jsonl"])
            self.assertEqual(2, out["assistant_turns"])
            self.assertEqual(6, out["tokens"]["claude-opus-5-5"]["output"])


if __name__ == "__main__":
    unittest.main()
