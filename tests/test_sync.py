"""os_sync.py, on a throwaway startup and a copy of startup-os that plays the next release.

Run from the startup-os root: python3 -m unittest discover
"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import os_sync
import scaffold
from tests.test_scaffold import ANSWERS, ROOT, build, git, run

SKILL = ".claude/skills/kill/SKILL.md"
GUARD = ".claude/hooks/work_guard.py"
SETTINGS = ".claude/settings.json"


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        self.repo, self.os = self.dir / "acme-os", self.dir / "startup-os"
        p = build(self.repo)
        self.assertEqual(0, p.returncode, p.stderr)
        git(self.repo, "init", "-q")
        self.commit()

    def commit(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "x")

    def release(self, version="0.2.0", **files):
        """Copy startup-os as another release. files: {class: {path: text, or None to drop it}}."""
        if self.os.exists():
            shutil.rmtree(self.os)
        shutil.copytree(ROOT, self.os, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        manifest = json.loads((self.os / "os-manifest.json").read_text(encoding="utf-8"))
        manifest["version"] = version
        for cls, changes in files.items():
            for path, text in changes.items():
                listed = manifest["files"][cls]
                if text is None:
                    listed.remove(path)
                    (self.os / "template" / path).unlink()
                    continue
                if path not in listed:
                    listed.append(path)
                (self.os / "template" / path).parent.mkdir(parents=True, exist_ok=True)
                (self.os / "template" / path).write_text(text, encoding="utf-8")
        (self.os / "os-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def sync(self, *args, source=None):
        return run([sys.executable, str((source or self.os) / "os_sync.py"), str(self.repo), *args], self.dir)

    def ok(self, *args, **kw):
        p = self.sync(*args, **kw)
        self.assertEqual(0, p.returncode, p.stdout + p.stderr)
        return p.stdout

    def refused(self, *args):
        before = self.snapshot()
        p = self.sync(*args)
        self.assertEqual(1, p.returncode, p.stdout + p.stderr)
        self.assertEqual(before, self.snapshot(), "a refused update writes nothing")
        return p.stdout

    def snapshot(self):
        return {str(p.relative_to(self.repo)): p.read_bytes() for p in self.repo.rglob("*")
                if p.is_file() and ".git" not in p.relative_to(self.repo).parts}

    def read(self, path):
        return (self.repo / path).read_text(encoding="utf-8")

    def write(self, path, text):
        (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / path).write_text(text, encoding="utf-8")

    def config(self, **changes):
        cfg = json.loads(self.read(scaffold.CONFIG))
        cfg.update(changes)
        self.write(scaffold.CONFIG, json.dumps(cfg, indent=2) + "\n")

    def settings(self, change):
        data = json.loads(self.read(SETTINGS))
        change(data)
        self.write(SETTINGS, json.dumps(data, indent=2) + "\n")

    def new_settings(self, change):
        data = json.loads((ROOT / "template" / SETTINGS).read_text(encoding="utf-8"))
        change(data)
        return json.dumps(data, indent=2) + "\n"


class TestSameVersion(Case):
    def test_scaffold_then_sync_leaves_no_diff(self):
        out = self.ok(source=ROOT)
        self.assertIn("changed 0 file(s)", out)
        self.assertEqual("", git(self.repo, "status", "--porcelain", "--untracked-files=all"))

    def test_round_trip_from_a_tag(self):
        """As the os-sync page does it: unpack a tag, scaffold from it, update to the next tag."""
        self.release("0.1.0")
        shutil.rmtree(self.repo)
        git(self.os, "init", "-q")
        git(self.os, "add", "-A")
        git(self.os, "commit", "-q", "-m", "one")
        git(self.os, "tag", "v0.1.0")
        (self.os / "template" / SKILL).write_text("next\n", encoding="utf-8")
        manifest = json.loads((self.os / "os-manifest.json").read_text(encoding="utf-8"))
        (self.os / "os-manifest.json").write_text(json.dumps({**manifest, "version": "0.2.0"}), encoding="utf-8")
        git(self.os, "commit", "-q", "-a", "-m", "two")
        git(self.os, "tag", "v0.2.0")
        for tag in ("v0.1.0", "v0.2.0"):
            (self.dir / tag).mkdir()
            git(self.os, "archive", "-o", str(self.dir / f"{tag}.tar"), tag)
            shutil.unpack_archive(self.dir / f"{tag}.tar", self.dir / tag)
        self.repo.mkdir()
        p = run([sys.executable, str(self.dir / "v0.1.0/scaffold.py"), "--answers", str(ANSWERS), str(self.repo)], self.dir)
        self.assertEqual(0, p.returncode, p.stderr)
        git(self.repo, "init", "-q")
        self.commit()
        self.assertIn("changed 0 file(s)", self.ok(source=self.dir / "v0.1.0"))
        self.assertEqual("", git(self.repo, "status", "--porcelain", "--untracked-files=all"))
        self.assertIn("startup-os 0.1.0 -> 0.2.0: changed 1 file(s)", self.ok(source=self.dir / "v0.2.0"))
        self.assertEqual({SKILL, scaffold.LOCK}, set(git(self.repo, "diff", "--name-only").split("\n")))

    def test_lock_holds_version_shas_and_manifest(self):
        lock = json.loads(self.read(scaffold.LOCK))
        manifest = json.loads((ROOT / "os-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], lock["version"])
        self.assertEqual(manifest["files"], lock["manifest"])
        self.assertEqual(git(self.repo, "hash-object", GUARD), lock["files"][GUARD])
        self.assertEqual({".gitignore", ".gitattributes"}, set(lock["blocks"]))

    def test_a_product_repo_line_in_gitignore_is_no_edit(self):
        shutil.rmtree(self.repo)
        answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
        answers["dev_repo"] = {"repo": "acme-robotics/acme-app", "branch": "main", "authors": []}
        (self.dir / "a.json").write_text(json.dumps(answers))
        self.assertEqual(0, build(self.repo, self.dir / "a.json").returncode)
        git(self.repo, "init", "-q")
        self.commit()
        self.assertIn("changed 0 file(s)", self.ok(source=ROOT))


class TestOsFiles(Case):
    def test_update_add_delete(self):
        extra = ".claude/skills/new-one/SKILL.md"
        self.release(os={SKILL: "new text\n", extra: "added\n", ".claude/skills/swot-analysis/SKILL.md": None})
        dry = self.ok("--dry-run")
        self.assertIn("would change 3 file(s)", dry)
        self.assertEqual("", git(self.repo, "status", "--porcelain", "--untracked-files=all"))
        self.ok()
        self.assertEqual(("new text\n", "added\n"), (self.read(SKILL), self.read(extra)))
        self.assertFalse((self.repo / ".claude/skills/swot-analysis").exists(), "the empty folder goes too")
        self.assertEqual("0.2.0", json.loads(self.read(scaffold.LOCK))["version"])
        self.commit()
        self.assertIn("changed 0 file(s)", self.ok())
        self.assertEqual("", git(self.repo, "status", "--porcelain", "--untracked-files=all"))

    def test_an_edited_file_is_refused_and_listed(self):
        self.write(SKILL, "mine\n")
        self.commit()
        self.release(os={GUARD: "# new\n"})
        out = self.refused()
        self.assertIn(f"{SKILL}: edited here", out)
        self.assertNotIn(GUARD, out)
        self.ok("--restore", SKILL)
        self.assertEqual((ROOT / "template" / SKILL).read_text(encoding="utf-8"), self.read(SKILL))
        self.assertEqual("# new\n", self.read(GUARD))

    def test_deleted_edited_then_dropped_and_in_the_way(self):
        gone, dropped, clash = ".claude/skills/kill/SKILL.md", ".claude/skills/swot-analysis/SKILL.md", "os/new.md"
        (self.repo / gone).unlink()
        self.write(dropped, "mine\n")
        self.write(clash, "mine\n")
        self.commit()
        self.release(os={dropped: None, clash: "theirs\n"})
        out = self.refused()
        self.assertIn(f"{gone}: deleted here", out)
        self.assertIn(f"{dropped}: edited here, and no longer part", out)
        self.assertIn(f"{clash}: a file of yours", out)

    def test_exclude(self):
        shutil.rmtree(self.repo / ".claude/skills/roadmap-planning")
        self.write(SKILL, "mine\n")
        self.config(exclude=[".claude/skills/roadmap-planning/", SKILL, "os/nothing.md"])
        self.commit()
        self.release(os={SKILL: "theirs\n"})
        out = self.ok()
        self.assertIn("exclude: os/nothing.md matches no file", out)
        self.assertEqual("mine\n", self.read(SKILL))
        self.assertFalse((self.repo / ".claude/skills/roadmap-planning").exists())
        self.config(exclude=[])
        self.commit()
        out = self.refused()
        self.assertIn(SKILL, out)
        self.assertNotIn("roadmap-planning", out, "a file that was never installed is just added")

    def test_bad_exclude(self):
        for bad in ("os", ["/etc/x"], ["../x"], ["os/*"], [""]):
            self.config(exclude=bad)
            self.commit()
            p = self.sync(source=ROOT)
            self.assertEqual(2, p.returncode, bad)
            self.assertIn("exclude", p.stderr)

    def test_local_files_and_seeds_stay(self):
        mine = {".claude/hooks/local_a.py": "# a\n", ".claude/agents/local-b.md": "b\n",
                ".claude/skills/local-c/SKILL.md": "c\n", "COMPANY.md": "ours\n", "wiki/log.md": "log\n"}
        for path, text in mine.items():
            self.write(path, text)
        (self.repo / "README.md").unlink()
        self.commit()
        self.release(os={SKILL: "new\n"}, seed={"COMPANY.md": "template v2\n", "README.md": "v2\n",
                                               "wiki/new.md": "# {{company}}\n", "wiki/overviews/sales.md": None})
        out = self.ok()
        self.assertIn("add wiki/new.md (yours from now on)", out)
        self.assertEqual(mine, {p: self.read(p) for p in mine})
        self.assertFalse((self.repo / "README.md").exists(), "a seed the startup deleted stays deleted")
        self.assertTrue((self.repo / "wiki/overviews/sales.md").exists())
        self.assertEqual("# Acme Robotics\n", self.read("wiki/new.md"))

    def test_no_shipped_file_has_a_local_name(self):
        files = json.loads((ROOT / "os-manifest.json").read_text(encoding="utf-8"))["files"]
        named = [p for c in files.values() for p in c if re.search(r"(^|/)local[-_]", p)]
        self.assertEqual([".claude/hooks/local_hooks.py"], named)

    def test_a_link_is_never_written_through(self):
        outside = self.dir / "outside.md"
        outside.write_text("keep\n")
        (self.repo / SKILL).unlink()
        try:
            (self.repo / SKILL).symlink_to(outside)
        except OSError:
            self.fail("this system cannot make links")
        self.commit()
        self.release(os={SKILL: "new\n"})
        self.assertIn("is a link", self.refused("--restore", SKILL))
        self.assertEqual("keep\n", outside.read_text())


class TestManagedBlocks(Case):
    def test_own_lines_stay(self):
        self.write(".gitignore", "top\n" + self.read(".gitignore") + "/mine/\n")
        self.commit()
        block = (ROOT / "template/.gitignore").read_text(encoding="utf-8")
        self.release(os={".gitignore": block.replace("*.pyc\n", "*.pyc\n*.new\n")})
        self.ok()
        text = self.read(".gitignore")
        self.assertTrue(text.startswith("top\n# managed block"))
        self.assertTrue(text.endswith("# end managed block\n/mine/\n"))
        self.assertIn("*.new\n", text)

    def test_an_edited_block_is_refused(self):
        self.write(".gitignore", self.read(".gitignore").replace("*.pyc\n", ""))
        self.commit()
        self.release()
        self.assertIn(".gitignore: the managed block was edited", self.refused())
        self.ok("--restore", ".gitignore")
        self.assertIn("*.pyc\n", self.read(".gitignore"))


class TestSettings(Case):
    def test_local_keys_stay_and_the_release_comes_in(self):
        def mine(d):
            d["permissions"]["allow"].append("Bash(ls:*)")
            d["permissions"]["defaultMode"] = "default"
            d["env"] = {"ACME": "1"}
            d["hooks"]["Stop"] = [{"hooks": [{"type": "command", "command": "true"}]}]
            del d["skillOverrides"]["page-cro"]
        self.settings(mine)
        self.commit()

        def theirs(d):
            d["permissions"]["allow"].append("Bash(git status)")
            d["skillOverrides"]["copywriting"] = "user-invocable-only"
            del d["skillOverrides"]["seo-audit"]
            d["hooks"]["PostToolUse"].pop(0)
            d["newKey"] = True
        self.release(merge={SETTINGS: self.new_settings(theirs)})
        self.ok()
        got = json.loads(self.read(SETTINGS))
        self.assertEqual(["Bash(ls:*)", "Bash(git status)"], got["permissions"]["allow"])
        self.assertEqual("default", got["permissions"]["defaultMode"])
        self.assertEqual({"ACME": "1"}, got["env"])
        self.assertIn("Stop", got["hooks"])
        self.assertEqual("user-invocable-only", got["skillOverrides"]["copywriting"])
        self.assertFalse({"page-cro", "seo-audit"} & set(got["skillOverrides"]))
        want = json.loads(self.new_settings(theirs))
        self.assertEqual((want["hooks"]["PostToolUse"], True), (got["hooks"]["PostToolUse"], got["newKey"]))
        self.commit()
        self.assertIn("changed 0 file(s)", self.ok())

    def test_a_removed_guard_is_refused(self):
        def mine(d):
            d["hooks"]["PreToolUse"].pop(0)
            d["env"] = {"ACME": "1"}
        self.settings(mine)
        self.commit()
        self.release()
        self.assertIn(f"{SETTINGS}: hooks.PreToolUse edited here", self.refused())
        self.ok("--restore", SETTINGS)
        got = json.loads(self.read(SETTINGS))
        self.assertEqual(json.loads(self.new_settings(lambda d: None))["hooks"], got["hooks"])
        self.assertEqual({"ACME": "1"}, got["env"], "a restore keeps the other settings")

    def test_the_same_new_hook_event_on_both_sides(self):
        self.settings(lambda d: d["hooks"].update(Stop=["mine"]))
        self.commit()
        self.release(merge={SETTINGS: self.new_settings(lambda d: d["hooks"].update(Stop=["theirs"]))})
        self.assertIn("hooks.Stop", self.refused())


class TestMigrations(Case):
    def migration(self, name, body):
        (self.os / "migrations" / name).write_text(body, encoding="utf-8")

    def test_the_runner_ships_empty(self):
        self.assertEqual([], os_sync.migrations((0, 0, 0), (99, 0, 0)))

    def test_they_run_once_in_order(self):
        body = ("def migrate(repo):\n    f = repo / 'wiki/log.md'\n"
                "    f.write_text(f.read_text(encoding='utf-8') + '%s\\n', encoding='utf-8')\n    return ['did %s']\n")
        self.release("1.10.0")
        for name in ("v0_1_0.py", "v1_9_0.py", "v1_10_0.py", "v2_0_0.py"):
            self.migration(name, body % (name, name))
        out = self.ok()
        self.assertTrue(self.read("wiki/log.md").endswith("v1_9_0.py\nv1_10_0.py\n"))
        self.assertIn("migration v1_9_0: did v1_9_0.py", out)
        self.commit()
        self.assertIn("ran 0 migration(s)", self.ok())

    def test_a_broken_one_leaves_the_old_version_in_the_lock(self):
        self.release("1.0.0")
        self.migration("v1_0_0.py", "def migrate(repo):\n    raise ValueError('no')\n")
        p = self.sync()
        self.assertEqual(2, p.returncode)
        self.assertIn("stopped halfway", p.stderr)
        self.assertNotEqual("1.0.0", json.loads(self.read(scaffold.LOCK))["version"])


class TestPreconditions(Case):
    def cannot(self, want, source=ROOT):
        p = self.sync(source=source)
        self.assertEqual(2, p.returncode, p.stdout)
        self.assertIn(want, p.stderr)

    def test_uncommitted_changes(self):
        self.write("COMPANY.md", "x\n")
        self.cannot("uncommitted changes")

    def test_no_lock(self):
        (self.repo / scaffold.LOCK).unlink()
        self.commit()
        self.cannot("os.lock.json is missing")

    def test_an_older_release(self):
        self.release("0.0.9")
        self.cannot("older 0.0.9", self.os)

    def test_not_a_repository(self):
        shutil.rmtree(self.repo / ".git")
        self.cannot("not the top folder of a git repository")


class TestRelease(unittest.TestCase):
    def test_the_changelog_has_the_version(self):
        version = json.loads((ROOT / "os-manifest.json").read_text(encoding="utf-8"))["version"]
        self.assertRegex((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), rf"(?m)^## v{re.escape(version)}\b")


if __name__ == "__main__":
    unittest.main()
