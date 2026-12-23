"""Manifest and identifier-scan tests.

Run from the startup-os root: python3 -m unittest discover
"""
import json
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import scan_identifiers as S

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "os-manifest.json").read_text(encoding="utf-8"))
CLASSES = ("os", "merge", "seed")


def repo_files():
    return S.tracked(ROOT)


class TestManifest(unittest.TestCase):
    def test_every_template_path_is_classified_exactly_once(self):
        listed = Counter(p for c in CLASSES for p in MANIFEST["files"][c])
        self.assertEqual(set(CLASSES), set(MANIFEST["files"]))
        self.assertEqual([], [p for p, n in listed.items() if n > 1], "listed twice")
        real = {n[len("template/"):] for n in repo_files() if n.startswith("template/")}
        self.assertEqual([], sorted(real - set(listed)), "not in the manifest")
        self.assertEqual([], sorted(set(listed) - real), "in the manifest, not in template/")

    def test_settings_is_the_only_merge_file(self):
        self.assertEqual([".claude/settings.json"], MANIFEST["files"]["merge"])

    def test_source_map_points_into_the_template(self):
        listed = [p for c in CLASSES for p in MANIFEST["files"][c]]
        for src, dst in MANIFEST["source_map"].items():
            if dst is not None:
                self.assertTrue(any(p == dst or (dst.endswith("/") and p.startswith(dst)) for p in listed), (src, dst))

    def test_managed_blocks_have_their_markers(self):
        for p in MANIFEST["managed_blocks"]:
            lines = (ROOT / "template" / p).read_text(encoding="utf-8").splitlines()
            self.assertTrue(lines[0].startswith("# managed block: startup-os"), p)
            self.assertEqual("# end managed block", lines[-1], p)

    def test_seed_folders_are_kept_in_git(self):
        for d in ("wiki/decisions", "wiki/signals", "wiki/pointers", "raw/pm-notes", "work/sales/deliverables/done"):
            self.assertIn(f"{d}/.gitkeep", MANIFEST["files"]["seed"])


class TestScan(unittest.TestCase):
    def test_this_repo_is_clean(self):
        _, found = S.scan(ROOT, ROOT / "os-manifest.json")
        self.assertEqual([], found)

    def test_each_kind_is_found(self):
        at, brace, hex4 = "@", "{", "0a1b"
        uuid = f"{hex4}{hex4}-{hex4}-{hex4}-{hex4}-{hex4}{hex4}{hex4}"
        cases = {
            "a.md": (f"write to ada{at}acme.test today", "email"),
            "near.md": (f"ada{at}example.com.evil.test", "email"),
            "b.md": (uuid, "uuid"),
            "c.md": ("see /ho" + "me/ada/x", "home-path"),
            "d.md": ("C:" + "\\Users\\ada", "home-path"),
            ".claude/hooks/work_guard.py": (brace * 2 + "company}}", "placeholder"),
            "e.png": ("\0\1", "binary"),
        }
        clean = {"ok.md": f"ada{at}example.com, bob{at}mail.example.com", "tests/fixtures/ids.txt": uuid,
                 "README.md": "# " + brace * 2 + "company}}", "empty.txt": ""}
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            subprocess.run(["git", "init", "-q", d], check=True)
            for name, text in {**{k: v[0] for k, v in cases.items()}, **clean}.items():
                (repo / name).parent.mkdir(parents=True, exist_ok=True)
                (repo / name).write_text(text, encoding="utf-8")
            _, found = S.scan(repo, ROOT / "os-manifest.json")
            self.assertEqual({k: v[1] for k, v in cases.items()}, {n: kind for n, _, kind in found})
            self.assertEqual(1, S.main([d]))

    def test_a_folder_that_is_no_repo_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(2, S.main([d]))


if __name__ == "__main__":
    unittest.main()
