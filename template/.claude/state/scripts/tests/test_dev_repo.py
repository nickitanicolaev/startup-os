"""Tests for dev_repo.py and its two consumers (hello_digest Recent ship, health_check dev-repo).

Run:  python3 -m unittest discover -s .claude/state/scripts/tests -v
Behavior at the boundaries: real git repositories (file:// remotes, no network) for
lookup, fetch and reads; a stubbed runner only where a timeout must be simulated.
"""
import atexit
import io
import os
import subprocess
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import os_fixture as F

SCRIPTS = Path(__file__).resolve().parent.parent


def load(script, repo):
    F.write_config(repo)  # consumers run git with cwd=REPO
    return F.load(script, repo)


_HOME = tempfile.TemporaryDirectory()
atexit.register(_HOME.cleanup)
_saved = os.environ.get("OS_REPO")
dev_repo = load("dev_repo", Path(_HOME.name) / "ws")
if _saved is None:
    os.environ.pop("OS_REPO")
else:
    os.environ["OS_REPO"] = _saved
ORIGIN = F.DEV_ORIGIN
DAY = 86400


def git(path, *args, env=None):
    return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True,
                          text=True, env={**os.environ, **(env or {})}).stdout.strip()


def make_checkout(path, origin=ORIGIN):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q")
    git(path, "symbolic-ref", "HEAD", "refs/heads/main")  # independent of init.defaultBranch
    git(path, "remote", "add", "origin", origin)
    return path


def commit(path, msg, when=None, name="Lin"):
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": "g@x", "GIT_COMMITTER_NAME": name,
           "GIT_COMMITTER_EMAIL": "g@x"}
    if when is not None:
        env.update(GIT_AUTHOR_DATE=f"@{int(when)} +0000", GIT_COMMITTER_DATE=f"@{int(when)} +0000")
    git(path, "commit", "-q", "--allow-empty", "-m", msg, env=env)


def clone(src, dst, *opts):
    subprocess.run(["git", "clone", "-q", *opts, f"file://{src}", str(dst)],
                   check=True, capture_output=True)
    return dst


class EnvCase(unittest.TestCase):
    """Isolates OS_DEV_REPO / OS_REPO / HOME per test."""

    def setUp(self):
        self._env = {k: os.environ.get(k) for k in ("OS_DEV_REPO", "OS_REPO", "HOME")}
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        os.environ["HOME"] = str(self.root / "home")  # no stray ~/acme-app

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def upstream(self, dated=None):
        """A source repo with `main` and `feature`, cloned over file://."""
        up = make_checkout(self.root / "up")
        for when in (dated or [None]):
            commit(up, f"c{when}", when)
        git(up, "branch", "feature")
        return up


class TestFind(EnvCase):
    def test_sibling_checkout_found_without_env(self):
        os.environ.pop("OS_DEV_REPO", None)
        pm = make_checkout(self.root / "acme-os", origin="https://github.com/x/acme-os")
        dev = make_checkout(self.root / "acme-app")
        self.assertEqual(dev, dev_repo.find(pm))

    def test_env_override_is_exclusive_and_resolved(self):
        dev = make_checkout(self.root / "elsewhere/nm")
        make_checkout(self.root / "acme-app")  # a sibling that must be ignored
        os.environ["OS_DEV_REPO"] = str(dev)
        self.assertEqual(dev, dev_repo.find(self.root / "acme-os"))
        os.environ["OS_DEV_REPO"] = str(self.root / "missing")
        self.assertIsNone(dev_repo.find(self.root / "acme-os"))
        cwd = os.getcwd()
        try:  # a relative override is resolved once, so -C and the checks agree
            os.chdir(self.root / "elsewhere")
            os.environ["OS_DEV_REPO"] = "nm"
            self.assertEqual(dev, dev_repo.find(self.root / "acme-os"))
        finally:
            os.chdir(cwd)

    def test_rejects_wrong_origin_and_empty_dir_inside_another_repo(self):
        wrong = make_checkout(self.root / "a/acme-app", origin="https://github.com/x/other")
        os.environ["OS_DEV_REPO"] = str(wrong)
        self.assertIsNone(dev_repo.find(self.root))
        pm = make_checkout(self.root / "acme-os", origin="https://github.com/x/acme-os")
        inner = pm / "acme-app"
        inner.mkdir()  # empty old-submodule folder: git would walk up to acme-os
        os.environ["OS_DEV_REPO"] = str(inner)
        self.assertIsNone(dev_repo.find(pm))

    def test_worktree_and_legacy_in_repo_checkout(self):
        os.environ.pop("OS_DEV_REPO", None)
        pm = make_checkout(self.root / "acme-os", origin="https://github.com/x/acme-os")
        commit(pm, "init")
        dev = make_checkout(self.root / "acme-app")
        wt = pm / ".claude/worktrees/agent-x"
        git(pm, "worktree", "add", "-q", str(wt))
        self.assertEqual(dev, dev_repo.find(wt), "a worktree must look next to the main checkout")
        # A local clone where the old submodule left a real checkout inside acme-os.
        (self.root / "acme-app").rename(self.root / "moved-away")
        legacy = make_checkout(pm / "acme-app")
        self.assertEqual(legacy, dev_repo.find(pm))


class TestFetchAndRead(EnvCase):
    def test_fetch_creates_origin_main_even_for_a_feature_clone(self):
        up = self.upstream()
        dev = clone(up, self.root / "acme-app", "--single-branch", "--branch", "feature")
        self.assertEqual((True, "OK"), dev_repo.fetch_main(dev))
        self.assertEqual(git(up, "rev-parse", "main"), git(dev, "rev-parse", "origin/main"))

    def test_shallow_history_is_never_cut_back(self):
        now = time.time()
        up = self.upstream(dated=[now - 30 * DAY, now - 25 * DAY, now - 20 * DAY, now - 2 * DAY, now - DAY])
        dev = clone(up, self.root / "acme-app", "--depth", "5")
        before = git(dev, "rev-list", "--count", "origin/main")
        self.assertTrue(dev_repo.fetch_main(dev)[0])
        self.assertEqual(before, git(dev, "rev-list", "--count", "origin/main"))

    def test_young_shallow_clone_falls_back_once_and_timeouts_are_not_retried(self):
        def stub(fail_rc):
            calls = []

            def run(cmd, timeout=60):
                calls.append(cmd)
                if "--is-shallow-repository" in cmd:
                    return 0, "true", ""
                if "fetch" in cmd and any(a.startswith("--shallow-since") for a in cmd):
                    return fail_rc, "", "no commits selected" if fail_rc > 0 else "timed out"
                return 0, "", ""  # no origin/main and no history: deepen
            return run, calls

        run, calls = stub(128)
        self.assertEqual((True, "OK"), dev_repo.fetch_main(Path("/x"), run=run))
        fetches = [c for c in calls if "fetch" in c]
        self.assertEqual(2, len(fetches))
        self.assertIn(dev_repo.MAIN_REFSPEC, fetches[1])
        run, calls = stub(-1)
        ok, verdict = dev_repo.fetch_main(Path("/x"), run=run)
        self.assertFalse(ok)
        self.assertIn("timed out", verdict)
        self.assertEqual(1, len([c for c in calls if "fetch" in c]))

    def test_read_main_ignores_the_working_tree(self):
        up = self.upstream()
        (up / "spec.md").write_text("v1\n")
        git(up, "add", "spec.md")
        commit(up, "v1")
        dev = clone(up, self.root / "acme-app")
        (up / "spec.md").write_text("v2\n")
        git(up, "add", "spec.md")
        commit(up, "v2")
        dev_repo.fetch_main(dev)
        self.assertEqual("v1\n", (dev / "spec.md").read_text())
        self.assertEqual("v2", dev_repo.read_main(dev, "spec.md").strip())
        self.assertIsNone(dev_repo.read_main(dev, "missing.md"))

    def test_side_branch_cut_inside_the_window_is_deepened_without_cutting_main(self):
        now = time.time()
        up = make_checkout(self.root / "up")
        for d in (40, 35, 30):
            commit(up, f"main {d}d", now - d * DAY)
        git(up, "checkout", "-q", "-b", "side")
        for d in (5, 3, 2):
            commit(up, f"side {d}d", now - d * DAY)
        git(up, "checkout", "-q", "main")
        env = {"GIT_AUTHOR_NAME": "G", "GIT_AUTHOR_EMAIL": "g@x", "GIT_COMMITTER_NAME": "G",
               "GIT_COMMITTER_EMAIL": "g@x", "GIT_AUTHOR_DATE": f"@{int(now - DAY)} +0000",
               "GIT_COMMITTER_DATE": f"@{int(now - DAY)} +0000"}
        git(up, "merge", "-q", "--no-ff", "side", "-m", "merge side", env=env)
        dev = clone(up, self.root / "acme-app", "--depth", "2")
        self.assertEqual("deepen", dev_repo._deepening_mode(dev, dev_repo.default_run))
        self.assertTrue(dev_repo.fetch_main(dev)[0])
        log = git(dev, "log", "--format=%s", "origin/main")
        self.assertIn("side 5d", log)
        self.assertIn("main 30d", log, "main-line history must not be cut back")

    def test_stale_shallow_lock_is_reported(self):
        up = self.upstream(dated=[time.time() - 2 * DAY, time.time() - DAY])
        dev = clone(up, self.root / "acme-app", "--depth", "1")
        lock = dev / ".git/shallow.lock"
        lock.write_text("")
        os.utime(lock, (time.time() - 3600, time.time() - 3600))
        ok, verdict = dev_repo.fetch_main(dev)
        self.assertFalse(ok)
        self.assertIn("shallow.lock", verdict)

    def test_read_main_keeps_bytes_and_whitespace(self):
        up = self.upstream()
        (up / "logo.bin").write_bytes(b"\xff\xfe\x00x")
        (up / "spaced.md").write_text("  v1\n\n")
        git(up, "add", "logo.bin", "spaced.md")
        commit(up, "files")
        dev = clone(up, self.root / "acme-app")
        self.assertEqual("  v1\n\n", dev_repo.read_main(dev, "spaced.md"))
        self.assertIsInstance(dev_repo.read_main(dev, "logo.bin"), str)

    def test_fetch_failure_is_reported_with_path_flag(self):
        dev = make_checkout(self.root / "acme-app", origin=f"file://{self.root}/missing/{F.DEV_SLUG}")
        commit(dev, "x")
        os.environ["OS_DEV_REPO"] = str(dev)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = dev_repo.main(["--fetch", "--path"])
        self.assertEqual(0, rc)
        self.assertEqual(str(dev), out.getvalue().strip())
        self.assertIn("fetch FAILED", err.getvalue())

    def test_path_flag_fails_loudly_inside_command_substitution(self):
        os.environ["OS_DEV_REPO"] = str(self.root / "missing")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = dev_repo.main(["--path"])
        self.assertEqual(1, rc)
        self.assertEqual(dev_repo.NOT_FOUND, out.getvalue().strip())
        self.assertFalse(Path(dev_repo.NOT_FOUND).exists())
        self.assertIn("attach acme-robotics/acme-app", err.getvalue())


class TestConsumers(EnvCase):
    def test_digest_recent_ship_reads_origin_main_of_the_checkout(self):
        dev = make_checkout(self.root / "acme-app")
        commit(dev, "feat: ship it (DEV-1)")
        git(dev, "update-ref", "refs/remotes/origin/main", "HEAD")
        os.environ["OS_DEV_REPO"] = str(dev)
        D = load("hello_digest", self.root / "acme-os")
        ship = D.recent_ship(do_fetch=False)
        self.assertEqual(str(dev), ship["path"])
        self.assertEqual(1, ship["commits_7d"])
        self.assertIn("DEV-1", ship["log"][0])

    def test_digest_missing_checkout_is_not_critical(self):
        os.environ["OS_DEV_REPO"] = str(self.root / "missing")
        D = load("hello_digest", self.root / "acme-os")
        ship = D.recent_ship(do_fetch=True)
        self.assertEqual("dev repo checkout not found", ship["error"])
        self.assertEqual(0, ship["commits_7d"])
        self.assertTrue(any("attach acme-robotics/acme-app" in w for w in D.WARNINGS))
        self.assertFalse(any(w.startswith("CRITICAL") for w in D.WARNINGS),
                         "a missing dev repo must not block the digest")

    def test_off_when_the_config_names_no_dev_repo(self):
        os.environ.pop("OS_DEV_REPO", None)
        repo = self.root / "acme-os"
        F.write_config(repo, dev_repo=None)
        os.environ["OS_REPO"] = str(repo)
        p = subprocess.run(["python3", str(SCRIPTS / "dev_repo.py"), "--path"], capture_output=True, text=True)
        self.assertEqual(1, p.returncode)
        self.assertEqual(dev_repo.NOT_FOUND, p.stdout.strip())

    def test_health_check_dev_repo(self):
        dev = make_checkout(self.root / "acme-app")
        commit(dev, "x")
        git(dev, "update-ref", "refs/remotes/origin/main", "HEAD")
        os.environ["OS_DEV_REPO"] = str(dev)
        H = load("health_check", self.root / "acme-os")
        status, msg = H.check_dev_repo()
        self.assertEqual("ok", status)
        self.assertIn(str(dev), msg)
        os.environ["OS_DEV_REPO"] = str(self.root / "missing")
        status, msg = H.check_dev_repo()
        self.assertEqual("fail", status)
        self.assertIn("attach acme-robotics/acme-app", msg)


if __name__ == "__main__":
    unittest.main()
