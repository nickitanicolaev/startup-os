"""Unit tests for hello_digest.py, goodbye_reconcile.py, lint_wiki.py, pm_gate.py and the dev repo guards.

Run:  python3 -m unittest discover -s .claude/state/scripts/tests -v
Covers: narrative-vs-structured deadlines, 7-day commitment visibility, lint counting + weekly cadence, header-mapped
tables, porcelain -z parsing (renames/spaces/two-column statuses),
fail-closed exits, cache gating, session-baseline scoping, H2/H4/H5 trend.
"""

import atexit
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from datetime import date
from pathlib import Path

import os_fixture as F

load = F.load
DEV = F.DEV_NAME

TODAY = "2031-07-16"


def fake_run_ok(sub_path=None):
    """A run() stub: every git call succeeds with empty output, except
    rev-parse --show-toplevel in the dev-repo checkout (returns sub_path)
    and its origin URL (names the configured dev repo)."""
    def _run(cmd, cwd=None, timeout=60):
        if "--show-toplevel" in cmd and sub_path:
            return 0, str(sub_path) + "\n", ""
        if "remote.origin.url" in cmd and sub_path:
            return 0, F.DEV_ORIGIN + "\n", ""
        return 0, "", ""
    return _run


class Fixture:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        atexit.register(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        for d in ["wiki/states", "wiki/decisions", "wiki/signals",
                  "wiki/entities/people", "wiki/concepts", "wiki/meetings",
                  "wiki/phases", "wiki/overviews", "wiki/sources",
                  "wiki/synthesis", "wiki/entities/companies",
                  "wiki/entities/vendors",
                  ".claude/state/sessions", DEV]:
            (self.repo / d).mkdir(parents=True, exist_ok=True)
        # Stand-in dev-repo checkout, selected explicitly via OS_DEV_REPO.
        (self.repo / DEV / ".git").write_text("gitdir: x\n")
        F.write_config(self.repo)
        os.environ["OS_DEV_REPO"] = str(self.repo / DEV)
        for page in ["current-sprint.md", "pending-decisions.md",
                     "active-blockers.md", "hot-signals.md",
                     "founder-attention.md"]:
            self.page(f"wiki/states/{page}",
                      f"---\nlast_refresh: {TODAY}\n---\n# x\n")
        self.page("wiki/states/active-tasks.md", DEFAULT_TASKS)
        self.page("wiki/states/commitments.md", DEFAULT_COMMITMENTS)
        self.page("wiki/log.md", f"## [2031-07-01] lint | pass\n"
                                 f"## [{TODAY}] edit | touched foo\n"
                                 f"Touched: foo.md\n")
        self.page("wiki/index.md", "## Decisions (1 — x)\n## Signals (0)\n")

    def page(self, rel, content):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


DEFAULT_TASKS = """---
last_refresh: 2031-07-16
---
### Active

| ID | Title | Specialty | Status | Opened | Owner | Summary |
|----|-------|-----------|--------|--------|-------|---------|
| PM-001 | Old open | PM | todo (medium) | 2031-07-01 | N | x |
| PM-002 | Parked | PM | backlog (low) | 2031-07-01 | N | x |
"""

DEFAULT_COMMITMENTS = """---
last_refresh: 2031-07-16
---
## Current state

### Open commitments

| Commitment | Owner | Made | Due | Source | Status |
|---|---|---|---|---|---|
| Handoff window | Ada + Grace | 2031-07-12 | 2031-07-20 | s | live |
| Cost re-derivation | Lin (external) | 2031-05-31 | none set — chase | s | chase |
| Passive intro | Max (external) | 2031-06-09 | none — PASSIVE-WAIT, no-chase | s | passive-wait |
| Vague due | Agent | 2031-06-17 | next session | s | queued |
"""


class TestDecisionDeadlines(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.mod = load("hello_digest", self.f.repo)
        self.mod.WARNINGS.clear()
        self.today = date(2031, 7, 16)

    def _decision(self, slug, extra):
        self.f.page(f"wiki/decisions/{slug}.md",
                    f"---\ncreated: 2031-06-01\ndecision_status: pending\n"
                    f"{extra}\n---\n# d\n")

    def test_narrative_embedded_date_is_not_past_due(self):
        self._decision("a", "decision_deadline: post-launch — flagged "
                            "/lint 2031-06-23: confirm at launch")
        d = self.mod.decisions(self.today)
        flags = d["pending"][0]["flags"]
        self.assertFalse(any("PAST" in f for f in flags), flags)
        self.assertEqual(d["pending"][0]["deadline_kind"], "narrative")

    def test_leading_date_past_due(self):
        self._decision("b", "decision_deadline: 2031-06-01 hard gate")
        d = self.mod.decisions(self.today)
        self.assertTrue(any("PAST" in f for f in d["pending"][0]["flags"]))

    def test_structured_field_wins(self):
        self._decision("c", "decision_deadline: next advisor call\n"
                            "decision_deadline_date: 2031-06-01")
        d = self.mod.decisions(self.today)
        self.assertTrue(any("structured" in f
                            for f in d["pending"][0]["flags"]))

    def test_missing_default_flagged_even_when_undated(self):
        # A narrative deadline with no default raised no flag.
        self._decision("e", "decision_deadline: deferred 2031-07-12 — after testing")
        flags = self.mod.decisions(self.today)["pending"][0]["flags"]
        self.assertIn("no default_if_no_decision", flags)
        self._decision("e", "decision_deadline: deferred — after testing\n"
                            "default_if_no_decision: no terms signed")
        flags = self.mod.decisions(self.today)["pending"][0]["flags"]
        self.assertNotIn("no default_if_no_decision", flags)

    def test_drift_risk_when_neither(self):
        self._decision("d", "tags: [x]")
        d = self.mod.decisions(self.today)
        self.assertTrue(any("drift-risk" in f
                            for f in d["pending"][0]["flags"]))


class TestCommitments(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.mod = load("hello_digest", self.f.repo)
        self.mod.WARNINGS.clear()
        self.today = date(2031, 7, 16)

    def test_due_within_7d_is_flagged(self):
        c = self.mod.commitments(self.today)
        handoff = next(x for x in c["open"] if "Handoff" in x["commitment"])
        self.assertTrue(any("due <=7d" in f for f in handoff["flags"]))

    def test_external_chase_escalates_but_not_passive_wait(self):
        c = self.mod.commitments(self.today)
        chase = next(x for x in c["open"] if "Cost" in x["commitment"])
        passive = next(x for x in c["open"] if "Passive" in x["commitment"])
        self.assertTrue(any("escalate" in f for f in chase["flags"]))
        self.assertFalse(passive["flags"])

    def test_undated_due_is_reported_not_dropped(self):
        c = self.mod.commitments(self.today)
        self.assertTrue(any(u["due_raw"] == "next session"
                            for u in c["undated"]))
        self.assertTrue(any("non-date Due" in w for w in self.mod.WARNINGS))


class TestTasksView(unittest.TestCase):
    def test_open_tasks_go_stale_after_7_days_and_backlog_does_not(self):
        f = Fixture()
        mod = load("hello_digest", f.repo)
        row = "| [SALES-003](../../tasks/SALES-003.md) | Compare A \\| B | SALES | blocked (high) | 2031-07-14 | N | x |\n"
        f.page("wiki/states/active-tasks.md", DEFAULT_TASKS + row)
        view = mod.tasks_view(date.fromisoformat(TODAY))
        self.assertEqual(["PM-001"], [t["id"] for t in view["stale"]])
        self.assertEqual([("PM-001", 15), ("PM-002", 15), ("SALES-003", 2)], [(t["id"], t["age_days"]) for t in view["active"]])


class TestTablesAndSignals(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.mod = load("hello_digest", self.f.repo)
        self.mod.WARNINGS.clear()
        self.today = date(2031, 7, 16)

    def test_header_reorder_still_parses(self):
        self.f.page("wiki/states/commitments.md", """---
last_refresh: 2031-07-16
---
### Open commitments

| Owner | Due | Made | Commitment | Source | Status |
|---|---|---|---|---|---|
| Ada (PM) | 2031-06-25 | 2031-06-12 | Reordered row | s | live |
""")
        c = self.mod.commitments(self.today)
        row = c["open"][0]
        self.assertEqual(row["due"], "2031-06-25")
        self.assertTrue(any("PAST DUE" in f for f in row["flags"]))

    def test_missing_column_is_critical_not_silent(self):
        self.f.page("wiki/states/commitments.md", """---
last_refresh: 2031-07-16
---
### Open commitments

| Thing | Who |
|---|---|
| x | y |
""")
        c = self.mod.commitments(self.today)
        self.assertEqual(c["open"], [])
        self.assertTrue(any(w.startswith("CRITICAL") and "column" in w
                            for w in self.mod.WARNINGS))

    def test_markdown_renders_every_active_signal(self):
        for i in range(1, 4):
            self.f.page(f"wiki/signals/2031-05-0{i}-sig{i}.md",
                        f"---\nsurfaced: 2031-05-0{i}\nseverity: high\n"
                        f"signal_status: active\n---\n# s\n")
        self.f.page("wiki/signals/old-resolved.md",
                    "---\nsurfaced: 2031-04-01\nseverity: low\n"
                    "signal_status: absorbed\n---\n# s\n")
        sig = self.mod.signals(self.today)
        self.assertEqual(sig["active_total"], 3)
        md = self.mod.render_md({
            "date": TODAY, "warnings": [], "state_freshness": [],
            "decisions": {"pending": [], "counts_by_status": {}},
            "signals": sig,
            "commitments": {"open": [], "flagged": [], "undated": []},
            "tasks": {"active": [], "stale": []},
            "recent_ship": {"fetch_verdict": "x", "cache_timestamp": "x",
                            "commits_7d": 0, "log": []},
            "lint_due": {"last_lint": None, "reason": "?"},
            "session_trend": {"sessions": [], "h2_soft_cap_exceedances": 0,
                              "h4_in_band": "0/0", "h5_goodbye_rate": "0/0"},
            "founder_attention": {"last_refresh": None, "age_days": None,
                                  "weekly_refresh_due": True},
        })
        for i in range(1, 4):
            self.assertIn(f"sig{i}", md)
        self.assertIn("stale>=14d", md)


class TestLintDueAndTrend(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.mod = load("hello_digest", self.f.repo)
        self.mod.WARNINGS.clear()

    def test_counts_unique_added_paths_and_weekly_cadence(self):
        # last lint 2031-07-01; today 2031-07-16 -> 15d -> weekly fires
        self.mod.run = lambda cmd, cwd=None, timeout=60: (
            0, "raw/a.md\nraw/b.md\nraw/c.md\nraw/d.md\n", "")
        r = self.mod.lint_due(date(2031, 7, 16))
        self.assertEqual(r["raw_paths_added_since"], 4)
        self.assertTrue(r["recommend_lint"])
        self.assertIn("weekly", r["reason"])
        self.assertNotIn("added >= 5", r["reason"])  # 4 < 5

    def test_lint_git_failure_is_critical(self):
        self.mod.run = lambda cmd, cwd=None, timeout=60: (128, "", "boom")
        self.mod.lint_due(date(2031, 7, 16))
        self.assertTrue(any(w.startswith("CRITICAL") and "lint" in w
                            for w in self.mod.WARNINGS))

    def test_session_trend_h2_h4_h5(self):
        s = self.f.repo / ".claude/state/sessions"
        (s / "2031-07-10-0900.yaml").write_text(
            "hello:\n  subagent_tokens: 200000\ngoodbye:\n"
            "  soft_cap_exceeded: true\n", encoding="utf-8")
        (s / "2031-07-11-0900.yaml").write_text(
            "hello:\n  subagent_tokens: 90000\n"
            "# goodbye: placeholder\n", encoding="utf-8")
        tr = self.mod.session_trend()
        self.assertEqual(tr["h2_soft_cap_exceedances"], 1)
        self.assertTrue(tr["h4_in_band"].startswith("1/2"))
        self.assertEqual(tr["h5_goodbye_rate"], "1/2")


class TestBusinessLine(unittest.TestCase):
    """Line 1 of /hello counts sales moves, not doc admin."""
    def setUp(self):
        self.f = Fixture()
        self.mod = load("hello_digest", self.f.repo)

    def test_sales_move_rule(self):
        mv = self.mod.sales_move
        self.assertEqual(mv("sales", "Called Acme about the pilot"), "op")
        self.assertEqual(mv("consumed", "work/relations/deliverables/2031-08-22-x-demo-email.md -> done"), "sent")
        self.assertEqual(mv("batch-ingest", "4 prospect meetings"), "meeting")
        self.assertEqual(mv("goodbye", "Globex demo held + invite SENT"), "outcome")
        self.assertIsNone(mv("edit", "Sprint 1 Pricing Calibration: bundle and credits"))
        self.assertIsNone(mv("register+validate", "work/sales/reference/onboarding-guide.md validated"))
        self.assertIsNone(mv("kill", "4 sales reference docs (demo script) archived"))
        self.assertIsNone(mv("phase-6a-ingest", "6 overview pages bootstrapped (brand/legal/sales)"))
        # Preparing a partner-onboarding guide is doc work, not a move.
        self.assertIsNone(mv("goodbye", "Session Close (`2031-11-02-1144`): sprint plan, task breakdown, "
                                        "one-page PDF, Sales Partner Onboarding & State Reconciliation"))
        self.assertIsNone(mv("consumed", "work/sales/deliverables/2031-08-23-first-cash-packaging.md -> done"))
        self.assertIsNone(mv("edit", "Sales call prep for the Globex pilot"))

    def test_newest_move_wins_over_newer_doc_admin(self):
        self.f.page("wiki/log.md", "# Log\n\n"
                    "## [2031-11-02] edit | Pricing calibration for the sprint scope\n\n"
                    "## [2031-10-20] sales | First demo booked with a customer\n\n")
        b = self.mod.business(date(2031, 11, 12))
        self.assertEqual((b["last_sales_entry"], b["last_sales_kind"], b["days_since_sales_entry"]),
                         ("2031-10-20", "op", 23))


class TestHelloFailClosedAndCache(unittest.TestCase):
    def _main(self, repo, argv, run_stub):
        mod = load("hello_digest", repo)
        mod.run = run_stub
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mod.main(argv)
        return code, out.getvalue(), err.getvalue(), mod

    def test_cache_written_normally_but_not_with_date_flag(self):
        f = Fixture()
        stub = fake_run_ok(sub_path=f.repo / DEV)
        cache = f.repo / ".claude/state/last_digest.json"

        code, _, _, _ = self._main(f.repo, ["--no-fetch", "--date", TODAY],
                                   stub)
        self.assertEqual(code, 0)
        self.assertFalse(cache.exists(), "--date must not write cache")

        code, _, _, _ = self._main(f.repo, ["--no-fetch"], stub)
        self.assertEqual(code, 0)
        self.assertTrue(cache.exists())
        d = json.loads(cache.read_text(encoding="utf-8"))
        self.assertEqual(d["script_version"], "2.0")
        self.assertIn("wiki_dirty_at_start", d)

    def test_missing_state_page_fails_closed(self):
        f = Fixture()
        (f.repo / "wiki/states/commitments.md").unlink()
        stub = fake_run_ok(sub_path=f.repo / DEV)
        code, out, err, _ = self._main(f.repo, ["--no-fetch"], stub)
        self.assertEqual(code, 1)
        self.assertIn("CRITICAL", out)
        self.assertFalse((f.repo / ".claude/state/last_digest.json").exists(),
                         "critical warnings must block the cache")


class TestGoodbyePorcelainAndFailClosed(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.mod = load("goodbye_reconcile", self.f.repo)
        self.mod.ERRORS.clear()

    def test_porcelain_rename_spaces_two_column(self):
        raw = ("R  wiki/decisions/new name.md\0wiki/decisions/old name.md\0"
               "AM wiki/signals/x.md\0"
               "?? wiki/states/y.md.bak\0"
               " D wiki/concepts/gone.md\0")
        entries = self.mod.parse_porcelain_z(raw)
        rows = [r for e in entries for r in self.mod.classify(e)]
        kinds = {(r["kind"], r["path"]) for r in rows}
        self.assertIn(("added", "wiki/decisions/new name.md"), kinds)
        self.assertIn(("deleted", "wiki/decisions/old name.md"), kinds)
        self.assertIn(("added", "wiki/signals/x.md"), kinds)      # AM
        self.assertIn(("added", "wiki/states/y.md.bak"), kinds)   # ??
        self.assertIn(("deleted", "wiki/concepts/gone.md"), kinds)

    def test_git_failure_exits_2_and_never_says_clean(self):
        self.mod.run = lambda cmd, cwd=None, timeout=60: (128, "", "fatal")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.mod.main([])
        self.assertEqual(code, 2)
        self.assertIn("ERRORS", out.getvalue())
        # must not claim a clean/no-op result (the ERROR banner may
        # legitimately contain the word "clean" in its warning text)
        self.assertNotIn("no session-scoped wiki changes",
                         out.getvalue())
        self.assertNotIn("nothing to reconcile", out.getvalue())

    def test_committed_changes_since_merge_base_are_seen(self):
        # The session committed 20+ times before /goodbye, and
        # wiki_diff() read `git status` only, so it reported no session changes at all.
        def fake(cmd, cwd=None, timeout=60):
            if "status" in cmd:
                return 0, "", ""
            if "merge-base" in cmd:
                return 0, "abc1234def\n", ""
            if "diff" in cmd:
                return 0, "M\0wiki/decisions/fresh.md\0R100\0wiki/a.md\0wiki/b.md\0", ""
            return 0, "", ""
        self.mod.run = fake
        out = io.StringIO()
        with redirect_stdout(out):
            code = self.mod.main(["--date", TODAY, "--no-baseline"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("merge-base with origin/main (abc1234)", text)
        self.assertIn("wiki/decisions/fresh.md", text)
        self.assertIn("renamed from wiki/a.md", text)

    def test_missing_index_header_is_error_not_no_drift(self):
        # fixture index.md lacks most section headers
        ic = self.mod.index_counts()
        self.assertTrue(any("Concepts" in p for p in ic["problems"]))

    def test_baseline_scoping_splits_pre_existing(self):
        cache = {"date": TODAY, "generated_at": "x",
                 "wiki_dirty_at_start": ["wiki/states/hot-signals.md"]}
        (self.f.repo / ".claude/state/last_digest.json").write_text(
            json.dumps(cache), encoding="utf-8")
        raw = (" M wiki/states/hot-signals.md\0"
               " M wiki/decisions/fresh.md\0")
        self.mod.run = lambda cmd, cwd=None, timeout=60: (
            (0, raw, "") if "status" in cmd else (0, "", ""))
        out = io.StringIO()
        with redirect_stdout(out):
            code = self.mod.main(["--date", TODAY])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("1 session-scoped change(s) + 1 pre-existing", text)
        self.assertIn("do NOT propose entries for these", text)
        # gap check must fire only for the session-scoped file
        self.assertIn("fresh.md changed but no today-entry", text)
        self.assertNotIn("hot-signals.md changed but no today-entry", text)


class TestLintWiki(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.mod = load("lint_wiki", self.f.repo)

    def test_catalog_check_detects_unindexed_and_dead_links(self):
        # Create an unindexed page
        self.f.page("wiki/decisions/2031-07-16-unindexed.md",
                    "---\ntitle: Unindexed\ntype: decision\n---\n# Unindexed\n")
        pages = self.mod.find_wiki_pages()
        self.assertIn("wiki/decisions/2031-07-16-unindexed.md", pages)

        findings = self.mod.check_index_catalog(pages)
        unindexed = [f for f in findings if f["type"] == "unindexed_page"]
        self.assertTrue(any("2031-07-16-unindexed.md" in f["page"] for f in unindexed))

        # Add link in index to nonexistent page
        self.f.page("wiki/index.md",
                    "## Decisions\n- [Ghost](decisions/ghost.md)\n")
        findings2 = self.mod.check_index_catalog(pages)
        dead = [f for f in findings2 if f["type"] == "dead_index_link"]
        self.assertTrue(any("ghost.md" in f["page"] for f in dead))

    def test_frontmatter_check_flags_missing_delimiters_and_type(self):
        self.f.page("wiki/concepts/broken.md", "# No frontmatter at all\n")
        pages = self.mod.find_wiki_pages()
        findings = self.mod.check_frontmatter(pages)
        self.assertTrue(any("broken.md" in f["page"] for f in findings))

    def test_pointer_health_flags_dangling_artifacts(self):
        (self.f.repo / "wiki/pointers").mkdir(parents=True, exist_ok=True)
        self.f.page("wiki/pointers/bad-pointer-status.md",
                    "---\nartifact_path: work/product/deliverables/nonexistent.md\n"
                    "artifact_status: in-progress\n---\n# Pointer\n")
        findings = self.mod.check_pointer_health()
        dangling = [f for f in findings if f["type"] == "pointer_dangling_path"]
        self.assertTrue(len(dangling) >= 1)

    def test_lint_wiki_unindexed_exclusions_align_with_reconcile(self):
        # templates, READMEs, CLAUDE.md, and state archive files should be excluded from unindexed findings
        (self.f.repo / "wiki/templates").mkdir(parents=True, exist_ok=True)
        self.f.page("wiki/templates/pointer.md", "# Template\n")
        self.f.page("wiki/README.md", "# Readme\n")
        self.f.page("wiki/CLAUDE.md", "# Claude\n")
        (self.f.repo / "wiki/states/archive").mkdir(parents=True, exist_ok=True)
        self.f.page("wiki/states/archive/closed-task.md", "# Archive\n")

        pages = self.mod.find_wiki_pages()
        findings = self.mod.check_index_catalog(pages)
        unindexed_pages = [f["page"] for f in findings if f["type"] == "unindexed_page"]

        self.assertNotIn("wiki/templates/pointer.md", unindexed_pages)
        self.assertNotIn("wiki/README.md", unindexed_pages)
        self.assertNotIn("wiki/CLAUDE.md", unindexed_pages)
        self.assertNotIn("wiki/states/archive/closed-task.md", unindexed_pages)

    def test_pointer_coverage_spans_all_of_work_but_not_exempt_trees(self):
        # Pointer coverage once looked only at
        # deliverables/. research/ stays exempt; a pointer with artifact_path clears the finding.
        (self.f.repo / "work/research").mkdir(parents=True, exist_ok=True)
        (self.f.repo / "work/research/some-study.md").write_text("# Study\n", encoding="utf-8")
        self.f.page("work/product/reference/ost.md", "# OST\n")
        self.f.page("work/legal/deliverables/memo.md", "# Memo\n")
        found = {f["page"] for f in self.mod.check_pointer_coverage()
                 if f["type"] == "unregistered_work_doc"}
        self.assertIn("work/product/reference/ost.md", found)
        self.assertIn("work/legal/deliverables/memo.md", found)
        self.assertNotIn("work/research/some-study.md", found)
        self.f.page("wiki/pointers/ost-status.md",
                    "---\nartifact_path: work/product/reference/ost.md\nartifact_status: in-progress\n---\n")
        found = {f["page"] for f in self.mod.check_pointer_coverage()}
        self.assertNotIn("work/product/reference/ost.md", found)
        # A registered folder README covers the pages under it and only those.
        self.f.page("work/sales/reference/kit/README.md", "# Kit\n")
        self.f.page("work/sales/reference/kit/customers/01-a.md", "# A\n")
        self.f.page("work/sales/reference/kit-notes.md", "# Notes\n")
        found = {f["page"] for f in self.mod.check_pointer_coverage()}
        self.assertIn("work/sales/reference/kit/customers/01-a.md", found)
        self.f.page("wiki/pointers/kit-status.md",
                    "---\nartifact_path: work/sales/reference/kit/README.md\nartifact_status: in-progress\n---\n")
        found = {f["page"] for f in self.mod.check_pointer_coverage()}
        self.assertNotIn("work/sales/reference/kit/customers/01-a.md", found)
        self.assertIn("work/sales/reference/kit-notes.md", found)

    def test_orphans_count_links_not_filename_mentions(self):
        # A page named only in wiki/log.md or in plain text is an orphan; a real link clears it.
        self.f.page("wiki/concepts/lonely.md", "---\ntitle: L\n---\n# L\n")
        self.f.page("wiki/log.md", "## [2031-07-16] edit | wrote [lonely](concepts/lonely.md)\n")
        self.f.page("wiki/concepts/mentions.md", "---\ntitle: M\n---\nSee lonely.md for more.\n")
        orphans = {f["page"] for f in self.mod.check_orphans(self.mod.find_wiki_pages())}
        self.assertIn("wiki/concepts/lonely.md", orphans)
        self.f.page("wiki/index.md", "## Concepts\n- [Lonely](concepts/lonely.md)\n")
        orphans = {f["page"] for f in self.mod.check_orphans(self.mod.find_wiki_pages())}
        self.assertNotIn("wiki/concepts/lonely.md", orphans)

    def test_strict_exits_1_on_high_and_0_when_clean(self):
        # CI runs --strict; a dead index link is HIGH and must fail the build.
        self.f.page("wiki/index.md", "## Decisions\n- [Ghost](decisions/ghost.md)\n")
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            self.mod.main(["--strict"])
        self.assertEqual(cm.exception.code, 1)
        self.f.page("wiki/index.md", "## Decisions (0)\n")
        with redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as cm:
            self.mod.main(["--strict"])
        self.assertEqual(cm.exception.code, 0)
        self.assertNotIn("100% clean", out.getvalue())


class TestPMGate(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture()

    def tearDown(self):
        self.fixture.tmp.cleanup()

    def test_pm_gate_catches_technical_specs_in_scope(self):
        mod = load("pm_gate", self.fixture.repo)
        rel_path = "work/product/scopes/test-scope.md"
        self.fixture.page(rel_path, """---
title: Test Scope
type: scope
---
# Test Scope
## Implementation
```sql
CREATE TABLE test_table (id INT PRIMARY KEY);
```
""")
        res = mod.audit_document(self.fixture.repo / rel_path)
        self.assertFalse(res["passed"])
        self.assertTrue(any("Database SQL DDL" in f for f in res["findings"]))

    def test_pm_gate_treats_scopes_folder_as_scope(self):
        # A doc in scopes/ without `type: scope` (e.g. type: handoff) still gets the scope checks.
        mod = load("pm_gate", self.fixture.repo)
        rel_path = "work/product/scopes/handoff-shaped.md"
        self.fixture.page(rel_path, "---\ntitle: Handoff Scope\ntype: handoff\n---\n# Handoff Scope\nPlain text.\n")
        res = mod.audit_document(self.fixture.repo / rel_path)
        self.assertTrue(any("Scope Rigor" in f for f in res["findings"]), res["findings"])

    def test_pm_gate_passes_clean_decision(self):
        mod = load("pm_gate", self.fixture.repo)
        rel_path = "wiki/decisions/2031-10-09-test-decision.md"
        self.fixture.page(rel_path, """---
title: Test Decision
type: decision
status: resolved
---
# Test Decision
## Context
Customer JTBD: warehouse managers need faster turnaround.
This is a two-way door (reversible).
Evidence from customer interviews shows high demand.
Failure risk / pre-mortem: may increase operational load.
Success threshold: 80% satisfaction.
""")
        res = mod.audit_document(self.fixture.repo / rel_path)
        self.assertTrue(res["passed"])
        self.assertEqual(res["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
