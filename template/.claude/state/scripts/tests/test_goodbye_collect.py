"""Tests for goodbye_collect.py (the /goodbye Step 0 fold-in of every chat's claude/* branch).

Run:  python3 -m unittest discover -s .claude/state/scripts/tests -v
Real git repositories in a temp dir: a bare "origin", chats that push claude/* branches,
and an evening chat (a shallow clone) that folds them in.
"""
import io
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import os_fixture as F

SCRIPTS = Path(__file__).resolve().parent.parent
ROOT = SCRIPTS.parents[2]
DAY = 86400


def git(path, *args, when=None):
    env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@x",
           "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@x"}
    if when is not None:
        env.update(GIT_AUTHOR_DATE=f"@{int(when)} +0000", GIT_COMMITTER_DATE=f"@{int(when)} +0000")
    return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True,
                          text=True, env=env).stdout.strip()


LOG = "# Log\n\nIntro line.\n\n## [2031-11-01] edit | base\n\nTouched: x\n"
INDEX = "# Index\n\n## Decisions (1)\n\n- [A](decisions/a.md) — base\n"


class TestFoldIn(unittest.TestCase):
    def setUp(self):
        self._env = os.environ.get("OS_REPO")
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name).resolve()
        self.origin = self.t / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(self.origin)], check=True)
        subprocess.run(["git", "--git-dir", str(self.origin), "symbolic-ref", "HEAD", "refs/heads/main"],
                       check=True)
        seed = self.t / "seed"
        seed.mkdir()
        git(seed, "init", "-q")
        git(seed, "symbolic-ref", "HEAD", "refs/heads/main")
        self.write(seed, {"wiki/log.md": LOG, "wiki/index.md": INDEX, "AGENTS.md": "rule one\n",
                          "wiki/states/s.md": "last_refresh: 2031-11-01\n",
                          ".gitattributes": (ROOT / ".gitattributes").read_text()})
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "base")
        git(seed, "remote", "add", "origin", f"file://{self.origin}")
        git(seed, "push", "-q", "origin", "main")
        self.seed = seed

    def tearDown(self):
        if self._env is None:
            os.environ.pop("OS_REPO", None)
        else:
            os.environ["OS_REPO"] = self._env
        self.tmp.cleanup()

    @staticmethod
    def write(repo, files):
        for rel, text in files.items():
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)

    def chat(self, name, files, when=None, depth=None):
        """A chat: clone, branch claude/<name>, commit edits, push."""
        w = self.t / f"chat-{name}"
        opts = ["--depth", str(depth)] if depth else []
        subprocess.run(["git", "clone", "-q", *opts, f"file://{self.origin}", str(w)],
                       check=True, capture_output=True)
        git(w, "checkout", "-q", "-b", f"claude/{name}")
        self.write(w, {k: v(w / k) if callable(v) else v for k, v in files.items()})
        git(w, "add", "-A")
        git(w, "commit", "-q", "-m", f"work in {name}", when=when)
        git(w, "push", "-q", "origin", f"claude/{name}")
        return w

    @staticmethod
    def log_entry(text):
        return lambda p: p.read_text().replace("Intro line.\n\n", f"Intro line.\n\n## [2031-11-12] edit | {text}\n\nTouched: y\n\n", 1)

    def load(self, repo):
        return F.load("goodbye_collect", repo)

    def run_main(self, mod, argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = mod.main(argv)
        return code, out.getvalue()

    def test_folds_every_fresh_branch_and_reports_the_rest(self):
        now = time.time()
        a = self.chat("a", {"wiki/log.md": self.log_entry("chat a"),
                            "wiki/index.md": lambda p: p.read_text() + "- [B](decisions/b.md) — from a\n"})
        c = self.chat("c", {"wiki/states/s.md": "last_refresh: 2031-11-12 chat c\n"})
        self.chat("b", {"AGENTS.md": "rule one, changed by b\n"})
        self.chat("old", {"notes.md": "old\n"}, when=now - 10 * DAY)
        done = self.chat("done", {"done.md": "x\n"})
        git(self.seed, "pull", "-q", "origin", "claude/done")
        git(self.seed, "push", "-q", "origin", "main")
        # The evening chat: a shallow clone with its own edits to the same files.
        eve = self.chat("evening", {"wiki/log.md": self.log_entry("evening chat"),
                                    "wiki/states/s.md": "last_refresh: 2031-11-12 evening\n",
                                    "AGENTS.md": "rule one, changed by evening\n"}, depth=1)
        mod = self.load(eve)

        code, out = self.run_main(mod, [])
        self.assertEqual(0, code)
        self.assertIn("to fold claude/a", out)
        self.assertIn("to fold claude/old", out, "every chat folds in, whatever its age")
        self.assertNotIn("claude/done", out)
        code, out = self.run_main(mod, ["--days", "7"])
        self.assertIn("stale claude/old", out)
        self.assertEqual(git(eve, "rev-parse", "HEAD"), git(eve, "rev-parse", "origin/claude/evening"),
                         "listing must not merge anything")

        code, out = self.run_main(mod, ["--merge"])
        self.assertEqual(1, code, out)
        self.assertIn("merged claude/a", out)
        self.assertIn("merged claude/c", out)
        self.assertIn("skipped claude/b", out)
        self.assertIn("conflict in AGENTS.md", out)
        self.assertIn("--resolve claude/b", out)
        self.assertIn("merged claude/a — 1 commit(s), 2 file(s)", out)
        log = (eve / "wiki/log.md").read_text()
        self.assertIn("chat a", log)
        self.assertIn("evening chat", log)
        self.assertIn("from a", (eve / "wiki/index.md").read_text())
        self.assertIn("evening", (eve / "wiki/states/s.md").read_text())
        self.assertEqual("rule one, changed by evening\n", (eve / "AGENTS.md").read_text())
        self.assertEqual("", git(eve, "status", "--porcelain", "--untracked-files=no"))
        self.assertFalse((eve / ".git/MERGE_HEAD").exists())
        merged = git(eve, "log", "--format=%s")
        self.assertIn("Fold in claude/a", merged)
        self.assertIn("work in old", merged)
        self.assertNotIn("work in b", merged)

        # /goodbye then folds the conflicting chat too: --resolve leaves the conflict for the agent.
        code, out = self.run_main(mod, ["--resolve", "claude/b", "--no-fetch"])
        self.assertEqual(3, code, out)
        self.assertIn("- AGENTS.md", out)
        (eve / "AGENTS.md").write_text("rule one, changed by evening and by b\n")
        git(eve, "add", "AGENTS.md")
        git(eve, "commit", "-q", "--no-edit")
        self.assertIn("work in b", git(eve, "log", "--format=%s"))
        code, out = self.run_main(mod, ["--no-fetch"])
        self.assertIn("nothing to fold in", out)
        del a, c, done

    def test_refuses_to_merge_into_a_dirty_tree(self):
        eve = self.chat("evening", {"x.md": "x\n"})
        self.chat("a", {"wiki/log.md": self.log_entry("chat a")})
        (eve / "x.md").write_text("uncommitted\n")
        code, out = self.run_main(self.load(eve), ["--merge"])
        self.assertEqual(2, code)
        self.assertIn("uncommitted changes", out)


if __name__ == "__main__":
    unittest.main()
